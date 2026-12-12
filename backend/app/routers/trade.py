from datetime import UTC, datetime
from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID, uuid4
from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.dependencies import get_current_user, require_permission
from app.models import AuditLog, InventoryMovement, Market, MarketShipment, Organization, ProduceLot, Stall, StallLease, TradeOrder, TradeOrderLine, User, WeighTicket
from app.schemas import InventoryMovementRead, LotCreate, LotRead, OrderCreate, OrderRead, OrderStatusUpdate, ShipmentCreate, ShipmentRead, ShipmentStatusUpdate, WeighTicketCreate, WeighTicketRead

router = APIRouter(tags=["produce, orders and weighing"])

def _market(market_id: UUID, user: User, db: Session, permission: str) -> Market:
    market = db.get(Market, market_id)
    if market is None or not market.is_active:
        raise HTTPException(status_code=404, detail="Market not found")
    require_permission(market.organization_id, user, db, permission)
    return market

def _order_number() -> str:
    return "BN-" + datetime.now(UTC).strftime("%y%m%d") + "-" + uuid4().hex[:8].upper()

def _existing_order(
    db: Session,
    buyer_organization_id: UUID,
    market_id: UUID,
    idempotency_key: str,
    items,
):
    existing = db.scalar(
        select(TradeOrder).where(
            TradeOrder.buyer_organization_id == buyer_organization_id,
            TradeOrder.idempotency_key == idempotency_key,
        )
    )
    if existing is None:
        return None
    if existing.market_id != market_id:
        raise HTTPException(status_code=409, detail="Idempotency key was already used for a different market")
    existing_lines = db.scalars(
        select(TradeOrderLine).where(TradeOrderLine.order_id == existing.id)
    ).all()
    expected = sorted(
        (str(item.produce_lot_id), Decimal(item.quantity_kg)) for item in items
    )
    actual = sorted(
        (str(line.produce_lot_id), Decimal(line.quantity_kg)) for line in existing_lines
    )
    if actual != expected:
        raise HTTPException(status_code=409, detail="Idempotency key was already used for a different order payload")
    return existing

@router.get("/markets/{market_id}/lots", response_model=list[LotRead])
def list_lots(market_id: UUID, organization_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    market = db.get(Market, market_id)
    if market is None or not market.is_active:
        raise HTTPException(status_code=404, detail="Market not found")
    catalog_org = db.get(Organization, organization_id)
    if catalog_org is None or not catalog_org.is_active or catalog_org.organization_type not in {"buyer", "supplier", "stallholder"}:
        raise HTTPException(status_code=404, detail="Active buyer or seller organization not found")
    require_permission(organization_id, user, db, "lots.read")
    return list(db.scalars(select(ProduceLot).where(ProduceLot.market_id == market_id, ProduceLot.status == "published").order_by(ProduceLot.created_at.desc())).all())

@router.post("/markets/{market_id}/lots", response_model=LotRead, status_code=status.HTTP_201_CREATED)
def create_lot(market_id: UUID, payload: LotCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    market = db.get(Market, market_id)
    if market is None or not market.is_active:
        raise HTTPException(status_code=404, detail="Market not found")
    seller = db.get(Organization, payload.seller_organization_id)
    if seller is None or not seller.is_active or seller.organization_type not in {"supplier", "stallholder"}:
        raise HTTPException(status_code=422, detail="Active supplier or stallholder organization is required")
    try:
        require_permission(market.organization_id, user, db, "lots.write")
    except HTTPException:
        # A stallholder may publish directly only when it has a current lease
        # inside this market. Supplier-market affiliation is not modelled yet,
        # so suppliers must be onboarded/published by the market operator.
        if seller.organization_type != "stallholder":
            raise
        require_permission(seller.id, user, db, "lots.write")
        now = datetime.now(UTC)
        active_lease_id = db.scalar(
            select(StallLease.id)
            .join(Stall, Stall.id == StallLease.stall_id)
            .where(
                Stall.market_id == market.id,
                StallLease.organization_id == seller.id,
                StallLease.status == "active",
                StallLease.starts_at <= now,
                or_(StallLease.ends_at.is_(None), StallLease.ends_at > now),
            )
            .limit(1)
        )
        if active_lease_id is None:
            raise
    lot = ProduceLot(market_id=market.id, seller_organization_id=seller.id, product_name=payload.product_name.strip(), grade=payload.grade, origin=payload.origin, harvest_date=payload.harvest_date, quantity_kg=payload.quantity_kg, reserved_kg=Decimal(0), unit_price_irr=payload.unit_price_irr, status="published")
    db.add(lot)
    try:
        db.flush()
        db.add(InventoryMovement(market_id=market.id, produce_lot_id=lot.id, movement_type="inbound", quantity_kg=lot.quantity_kg, actor_user_id=user.id))
        db.add(AuditLog(organization_id=market.organization_id, actor_user_id=user.id, action="lot.published", resource_type="produce_lot", resource_id=str(lot.id)))
        db.commit()
        db.refresh(lot)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Could not publish produce lot")
    return lot

@router.post("/markets/{market_id}/orders", response_model=OrderRead, status_code=status.HTTP_201_CREATED)
def create_order(market_id: UUID, payload: OrderCreate, idempotency_key: str = Header(min_length=8, max_length=100, alias="Idempotency-Key"), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    market = db.get(Market, market_id)
    if market is None or not market.is_active:
        raise HTTPException(status_code=404, detail="Market not found")
    buyer = db.get(Organization, payload.buyer_organization_id)
    if buyer is None or not buyer.is_active or buyer.organization_type != "buyer":
        raise HTTPException(status_code=422, detail="Active buyer organization is required")
    require_permission(buyer.id, user, db, "orders.write")
    existing = _existing_order(db, buyer.id, market_id, idempotency_key, payload.items)
    if existing:
        return existing
    order = TradeOrder(market_id=market_id, buyer_organization_id=buyer.id, order_number=_order_number(), status="pending", total_amount_irr=Decimal(0), idempotency_key=idempotency_key)
    total = Decimal(0)
    try:
        db.add(order)
        db.flush()
        for item in payload.items:
            lot = db.scalar(select(ProduceLot).where(ProduceLot.id == item.produce_lot_id, ProduceLot.market_id == market_id).with_for_update())
            if lot is None or lot.status != "published":
                raise HTTPException(status_code=404, detail="A selected produce lot is unavailable")
            available = lot.quantity_kg - lot.reserved_kg - lot.fulfilled_kg
            if item.quantity_kg > available:
                raise HTTPException(status_code=409, detail=f"Insufficient available quantity for lot {lot.id}")
            line_total = (item.quantity_kg * lot.unit_price_irr).quantize(Decimal(1), rounding=ROUND_HALF_UP)
            lot.reserved_kg += item.quantity_kg
            if lot.reserved_kg + lot.fulfilled_kg >= lot.quantity_kg:
                lot.status = "sold_out"
            total += line_total
            db.add(TradeOrderLine(order_id=order.id, produce_lot_id=lot.id, seller_organization_id=lot.seller_organization_id, product_name_snapshot=lot.product_name, quantity_kg=item.quantity_kg, unit_price_irr=lot.unit_price_irr, line_total_irr=line_total))
            db.add(InventoryMovement(market_id=market.id, produce_lot_id=lot.id, order_id=order.id, movement_type="reserve", quantity_kg=item.quantity_kg, actor_user_id=user.id))
        order.total_amount_irr = total
        db.add(AuditLog(organization_id=db.get(Market, market_id).organization_id, actor_user_id=user.id, action="order.created", resource_type="trade_order", resource_id=str(order.id)))
        db.commit()
        db.refresh(order)
        return order
    except HTTPException:
        db.rollback()
        raise
    except IntegrityError:
        db.rollback()
        existing = _existing_order(db, buyer.id, market_id, idempotency_key, payload.items)
        if existing:
            return existing
        raise HTTPException(status_code=409, detail="Order could not be created; retry with the same idempotency key")

@router.get("/markets/{market_id}/orders", response_model=list[OrderRead])
def list_orders(market_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _market(market_id, user, db, "orders.read")
    return list(db.scalars(select(TradeOrder).where(TradeOrder.market_id == market_id).order_by(TradeOrder.created_at.desc())).all())

@router.patch("/orders/{order_id}/status", response_model=OrderRead)
def update_order_status(order_id: UUID, payload: OrderStatusUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    order = db.scalar(select(TradeOrder).where(TradeOrder.id == order_id).with_for_update())
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")
    market = db.get(Market, order.market_id)
    if market is None or not market.is_active:
        raise HTTPException(status_code=404, detail="Market not found")
    if payload.status == "cancelled" and order.status in {"pending", "confirmed"}:
        try:
            require_permission(order.buyer_organization_id, user, db, "orders.write")
        except HTTPException as buyer_access_error:
            try:
                require_permission(market.organization_id, user, db, "orders.fulfill")
            except HTTPException:
                raise buyer_access_error
    else:
        require_permission(market.organization_id, user, db, "orders.fulfill")
    allowed = {"pending": {"confirmed","cancelled"}, "confirmed": {"completed","cancelled"}, "cancelled": set(), "completed": set()}
    if payload.status not in allowed[order.status]:
        raise HTTPException(status_code=409, detail=f"Transition from {order.status} to {payload.status} is not allowed")
    lines_for_validation = db.scalars(select(TradeOrderLine).where(TradeOrderLine.order_id == order.id)).all()
    ordered_quantity = sum((line.quantity_kg for line in lines_for_validation), Decimal(0))
    tickets_for_validation = db.scalars(select(WeighTicket).where(WeighTicket.order_id == order.id)).all()
    weighed_quantity = sum((ticket.net_kg for ticket in tickets_for_validation), Decimal(0))
    if payload.status == "cancelled" and tickets_for_validation:
        raise HTTPException(status_code=409, detail="An order with recorded weigh tickets cannot be cancelled")
    if payload.status == "completed" and weighed_quantity != ordered_quantity:
        raise HTTPException(status_code=409, detail="Total net weight must equal the ordered quantity before completion")
    if payload.status in {"cancelled", "completed"}:
        lines = db.scalars(select(TradeOrderLine).where(TradeOrderLine.order_id == order.id)).all()
        for line in lines:
            lot = db.scalar(select(ProduceLot).where(ProduceLot.id == line.produce_lot_id).with_for_update())
            if lot:
                if lot.reserved_kg < line.quantity_kg:
                    raise HTTPException(status_code=409, detail="Inventory reservation invariant failed; manual reconciliation is required")
                lot.reserved_kg -= line.quantity_kg
                if payload.status == "completed":
                    lot.fulfilled_kg += line.quantity_kg
                    movement_type = "fulfill"
                else:
                    movement_type = "release"
                db.add(InventoryMovement(market_id=market.id, produce_lot_id=lot.id, order_id=order.id, movement_type=movement_type, quantity_kg=line.quantity_kg, actor_user_id=user.id))
                if lot.status == "sold_out" and (lot.reserved_kg + lot.fulfilled_kg) < lot.quantity_kg:
                    lot.status = "published"
                if (lot.reserved_kg + lot.fulfilled_kg) >= lot.quantity_kg:
                    lot.status = "sold_out"
    order.status = payload.status
    order.updated_at = datetime.now(UTC)
    db.add(AuditLog(organization_id=market.organization_id, actor_user_id=user.id, action=f"order.{payload.status}", resource_type="trade_order", resource_id=str(order.id)))
    db.commit()
    db.refresh(order)
    return order

@router.post("/orders/{order_id}/weigh-tickets", response_model=WeighTicketRead, status_code=status.HTTP_201_CREATED)
def create_weigh_ticket(order_id: UUID, payload: WeighTicketCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    order = db.scalar(select(TradeOrder).where(TradeOrder.id == order_id).with_for_update())
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")
    market = _market(order.market_id, user, db, "orders.fulfill")
    if order.status != "confirmed":
        raise HTTPException(status_code=409, detail="Only confirmed orders can be weighed")
    if payload.net_kg != payload.gross_kg - payload.tare_kg:
        raise HTTPException(status_code=422, detail="Net weight must equal gross minus tare")
    order_lines = db.scalars(select(TradeOrderLine).where(TradeOrderLine.order_id == order.id)).all()
    ordered_quantity = sum((line.quantity_kg for line in order_lines), Decimal(0))
    previous_tickets = db.scalars(select(WeighTicket.net_kg).where(WeighTicket.order_id == order.id)).all()
    weighed_quantity = sum(previous_tickets, Decimal(0))
    if payload.net_kg > ordered_quantity - weighed_quantity:
        raise HTTPException(status_code=409, detail="Recorded net weight would exceed the order quantity")
    shipment = None
    if payload.shipment_id:
        shipment = db.scalar(select(MarketShipment).where(MarketShipment.id == payload.shipment_id).with_for_update())
        if shipment is None or shipment.order_id != order.id or shipment.status not in {"loading", "in_transit"}:
            raise HTTPException(status_code=422, detail="Shipment must belong to this order and be loading or in transit")
        if shipment.vehicle_plate != payload.vehicle_plate.strip().upper():
            raise HTTPException(status_code=422, detail="Vehicle plate must match the selected shipment")
    ticket = WeighTicket(market_id=market.id, order_id=order.id, shipment_id=shipment.id if shipment else None, ticket_number="WT-" + uuid4().hex[:10].upper(), vehicle_plate=payload.vehicle_plate.strip().upper(), gross_kg=payload.gross_kg, tare_kg=payload.tare_kg, net_kg=payload.net_kg, capture_method="manual", operator_user_id=user.id)
    db.add(ticket)
    db.add(AuditLog(organization_id=market.organization_id, actor_user_id=user.id, action="weigh_ticket.created", resource_type="weigh_ticket", resource_id=str(ticket.id)))
    db.commit()
    db.refresh(ticket)
    return ticket


@router.get("/orders/{order_id}/weigh-tickets", response_model=list[WeighTicketRead])
def list_weigh_tickets(order_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    order = db.get(TradeOrder, order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")
    market = _market(order.market_id, user, db, "orders.read")
    return list(db.scalars(select(WeighTicket).where(WeighTicket.order_id == order.id, WeighTicket.market_id == market.id).order_by(WeighTicket.captured_at)).all())


@router.get("/organizations/{organization_id}/orders", response_model=list[OrderRead])
def list_buyer_orders(organization_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_permission(organization_id, user, db, "orders.read")
    organization = db.get(Organization, organization_id)
    if organization is None or organization.organization_type != "buyer":
        raise HTTPException(status_code=404, detail="Buyer organization not found")
    return list(db.scalars(select(TradeOrder).where(TradeOrder.buyer_organization_id == organization_id).order_by(TradeOrder.created_at.desc())).all())


@router.post("/orders/{order_id}/shipments", response_model=ShipmentRead, status_code=status.HTTP_201_CREATED)
def create_shipment(order_id: UUID, payload: ShipmentCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    order = db.scalar(select(TradeOrder).where(TradeOrder.id == order_id).with_for_update())
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")
    market = _market(order.market_id, user, db, "orders.fulfill")
    if order.status != "confirmed":
        raise HTTPException(status_code=409, detail="Only confirmed orders can be scheduled for shipment")
    logistics_org = db.get(Organization, payload.logistics_organization_id)
    if logistics_org is None or not logistics_org.is_active or logistics_org.organization_type != "logistics":
        raise HTTPException(status_code=422, detail="Active logistics organization is required")
    if payload.planned_at.tzinfo is None:
        raise HTTPException(status_code=422, detail="planned_at must include a timezone offset")
    shipment = MarketShipment(
        order_id=order.id,
        logistics_organization_id=logistics_org.id,
        shipment_number="SHP-" + uuid4().hex[:10].upper(),
        vehicle_plate=payload.vehicle_plate.strip().upper(),
        driver_name=payload.driver_name,
        driver_phone=payload.driver_phone,
        status="planned",
        planned_at=payload.planned_at,
        created_by_user_id=user.id,
    )
    db.add(shipment)
    db.add(AuditLog(organization_id=market.organization_id, actor_user_id=user.id, action="shipment.created", resource_type="market_shipment", resource_id=str(shipment.id)))
    db.commit()
    db.refresh(shipment)
    return shipment

@router.get("/orders/{order_id}/shipments", response_model=list[ShipmentRead])
def list_shipments(order_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    order = db.get(TradeOrder, order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")
    _market(order.market_id, user, db, "orders.read")
    return list(db.scalars(select(MarketShipment).where(MarketShipment.order_id == order.id).order_by(MarketShipment.planned_at)).all())

@router.patch("/shipments/{shipment_id}/status", response_model=ShipmentRead)
def update_shipment_status(shipment_id: UUID, payload: ShipmentStatusUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    shipment = db.scalar(select(MarketShipment).where(MarketShipment.id == shipment_id).with_for_update())
    if shipment is None:
        raise HTTPException(status_code=404, detail="Shipment not found")
    order = db.get(TradeOrder, shipment.order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")
    market = _market(order.market_id, user, db, "orders.fulfill")
    allowed = {
        "planned": {"loading", "cancelled"},
        "loading": {"in_transit", "cancelled"},
        "in_transit": {"delivered"},
        "delivered": set(),
        "cancelled": set(),
    }
    if payload.status not in allowed[shipment.status]:
        raise HTTPException(status_code=409, detail=f"Transition from {shipment.status} to {payload.status} is not allowed")
    if payload.status == "delivered":
        ticket = db.scalar(select(WeighTicket.id).where(WeighTicket.shipment_id == shipment.id))
        if ticket is None:
            raise HTTPException(status_code=409, detail="A weigh ticket is required before delivery confirmation")
    now = datetime.now(UTC)
    shipment.status = payload.status
    if payload.status == "in_transit":
        shipment.dispatched_at = now
    if payload.status == "delivered":
        shipment.delivered_at = now
    db.add(AuditLog(organization_id=market.organization_id, actor_user_id=user.id, action=f"shipment.{payload.status}", resource_type="market_shipment", resource_id=str(shipment.id)))
    db.commit()
    db.refresh(shipment)
    return shipment


@router.get("/markets/{market_id}/inventory-movements", response_model=list[InventoryMovementRead])
def list_inventory_movements(market_id: UUID, limit: int = 100, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    market = _market(market_id, user, db, "lots.read")
    safe_limit = max(1, min(limit, 500))
    return list(db.scalars(select(InventoryMovement).where(InventoryMovement.market_id == market.id).order_by(InventoryMovement.created_at.desc()).limit(safe_limit)).all())
