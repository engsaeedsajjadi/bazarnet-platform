
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_permission
from app.models import (
    AccountingPeriod, AuditLog, BankReconciliationLine, FinanceAccount, FinancePayment,
    JournalEntry, JournalLine, Market, MarketCommissionRule, Organization,
    SettlementBatch, SettlementLine, TradeInvoice, TradeOrder, TradeOrderLine, User, WeighTicket,
)
from app.settlement_schemas import (
    BankReconciliationRead, BankStatementLineCreate, CommissionRuleRead, CommissionRuleWrite,
    PaymentCreate, PaymentRead, SettlementCreate, SettlementRead, TradeInvoiceRead,
)

router = APIRouter(tags=["finance settlements"])
IRAN_TZ = ZoneInfo("Asia/Tehran")


def _market_access(market_id: UUID, user: User, db: Session):
    market = db.get(Market, market_id)
    if market is None or not market.is_active:
        raise HTTPException(status_code=404, detail="Market not found")
    require_permission(market.organization_id, user, db, "finance.settlements.manage")
    return market


def _operator_invoice_query(organization_id: UUID, invoice_id: UUID | None = None):
    query = select(TradeInvoice).join(Market, Market.id == TradeInvoice.market_id).where(
        Market.organization_id == organization_id,
    )
    if invoice_id is not None:
        query = query.where(TradeInvoice.id == invoice_id)
    return query


def _existing_payment(
    db: Session,
    organization_id: UUID,
    idempotency_key: str,
    *,
    direction: str,
    invoice_id: UUID | None = None,
    settlement_batch_id: UUID | None = None,
):
    existing = db.scalar(select(FinancePayment).where(
        FinancePayment.organization_id == organization_id,
        FinancePayment.idempotency_key == idempotency_key,
    ))
    if existing is None:
        return None
    if (
        existing.direction != direction
        or existing.invoice_id != invoice_id
        or existing.settlement_batch_id != settlement_batch_id
    ):
        raise HTTPException(status_code=409, detail="Idempotency key was already used for a different payment resource")
    return existing


def _account(db: Session, organization_id: UUID, code: str):
    account = db.scalar(select(FinanceAccount).where(
        FinanceAccount.organization_id == organization_id,
        FinanceAccount.code == code,
        FinanceAccount.is_active.is_(True),
    ))
    if account is None:
        raise HTTPException(status_code=409, detail=f"Required finance account {code} is not configured")
    return account


def _open_period(db: Session, organization_id: UUID, on_date):
    period = db.scalar(select(AccountingPeriod).where(
        AccountingPeriod.organization_id == organization_id,
        AccountingPeriod.status == "open",
        AccountingPeriod.starts_on <= on_date,
        AccountingPeriod.ends_on >= on_date,
    ).with_for_update())
    if period is None:
        raise HTTPException(status_code=409, detail="No open accounting period covers the transaction date")
    return period


def _post_journal(db: Session, organization_id: UUID, description: str, key: str, lines, user: User):
    existing = db.scalar(select(JournalEntry).where(
        JournalEntry.organization_id == organization_id,
        JournalEntry.idempotency_key == key,
    ))
    if existing:
        return existing
    today = datetime.now(IRAN_TZ).date()
    period = _open_period(db, organization_id, today)
    entry = JournalEntry(
        organization_id=organization_id, accounting_period_id=period.id,
        entry_number="JE-" + uuid4().hex[:12].upper(), accounting_date=today,
        description=description[:500], idempotency_key=key, created_by_user_id=user.id,
    )
    entry.lines = [
        JournalLine(
            account_id=account.id, counterparty_organization_id=counterparty_id,
            description=line_description[:255] if line_description else None,
            debit_irr=debit, credit_irr=credit,
        )
        for account, counterparty_id, debit, credit, line_description in lines
    ]
    db.add(entry)
    db.flush()
    return entry


@router.put("/markets/{market_id}/finance/commission-rule", response_model=CommissionRuleRead)
def set_commission_rule(market_id: UUID, payload: CommissionRuleWrite, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    market = _market_access(market_id, user, db)
    rule = db.scalar(select(MarketCommissionRule).where(MarketCommissionRule.market_id == market.id).with_for_update())
    if rule is None:
        rule = MarketCommissionRule(market_id=market.id, commission_basis_points=payload.commission_basis_points, is_active=payload.is_active, updated_by_user_id=user.id)
        db.add(rule)
    else:
        rule.commission_basis_points = payload.commission_basis_points
        rule.is_active = payload.is_active
        rule.updated_by_user_id = user.id
        rule.updated_at = datetime.now(IRAN_TZ)
    db.add(AuditLog(organization_id=market.organization_id, actor_user_id=user.id, action="finance.commission_rule.updated", resource_type="market_commission_rule", resource_id=str(rule.id)))
    db.commit()
    db.refresh(rule)
    return rule


@router.post("/orders/{order_id}/finance/invoices", response_model=list[TradeInvoiceRead], status_code=status.HTTP_201_CREATED)
def issue_trade_invoices(order_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    order = db.scalar(select(TradeOrder).where(TradeOrder.id == order_id).with_for_update())
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")
    market = db.get(Market, order.market_id)
    if market is None:
        raise HTTPException(status_code=404, detail="Market not found")
    require_permission(market.organization_id, user, db, "finance.settlements.manage")
    if order.status != "completed":
        raise HTTPException(status_code=409, detail="Invoices can only be issued after order completion")
    lines = list(db.scalars(select(TradeOrderLine).where(TradeOrderLine.order_id == order.id)).all())
    tickets = list(db.scalars(select(WeighTicket.net_kg).where(WeighTicket.order_id == order.id)).all())
    if sum(tickets, Decimal(0)) != sum((line.quantity_kg for line in lines), Decimal(0)):
        raise HTTPException(status_code=409, detail="Weigh tickets do not reconcile to the completed order quantity")
    rule = db.scalar(select(MarketCommissionRule).where(MarketCommissionRule.market_id == market.id))
    basis_points = rule.commission_basis_points if rule and rule.is_active else 0
    existing = list(db.scalars(select(TradeInvoice).where(TradeInvoice.order_id == order.id)).all())
    if existing:
        return existing
    grouped = {}
    for line in lines:
        item = grouped.setdefault(line.seller_organization_id, {"gross": Decimal(0), "lines": []})
        item["gross"] += line.line_total_irr
        item["lines"].append(line)
    ar = _account(db, market.organization_id, "1200")
    ap = _account(db, market.organization_id, "2100")
    commission = _account(db, market.organization_id, "4100")
    issued = []
    try:
        for seller_id, item in grouped.items():
            gross = item["gross"]
            commission_amount = (gross * Decimal(basis_points) / Decimal(10000)).quantize(Decimal(1), rounding=ROUND_HALF_UP)
            net = gross - commission_amount
            invoice_key = f"trade-invoice:{order.id}:{seller_id}"
            if gross <= 0:
                raise HTTPException(status_code=409, detail="A seller invoice requires a positive trade value")
            journal_lines = [(ar, order.buyer_organization_id, gross, Decimal(0), "Buyer trade receivable")]
            if net > 0:
                journal_lines.append((ap, seller_id, Decimal(0), net, "Seller payable after commission"))
            if commission_amount > 0:
                journal_lines.append((commission, None, Decimal(0), commission_amount, "Market commission revenue"))
            journal = _post_journal(db, market.organization_id, f"Trade invoice for order {order.order_number}", invoice_key, journal_lines, user)
            invoice = TradeInvoice(
                market_id=market.id, order_id=order.id, buyer_organization_id=order.buyer_organization_id,
                seller_organization_id=seller_id, invoice_number="INV-" + uuid4().hex[:12].upper(),
                gross_amount_irr=gross, commission_irr=commission_amount, net_payable_irr=net,
                commission_basis_points=basis_points, journal_entry_id=journal.id,
            )
            db.add(invoice)
            issued.append(invoice)
        db.add(AuditLog(organization_id=market.organization_id, actor_user_id=user.id, action="finance.trade_invoices.issued", resource_type="trade_order", resource_id=str(order.id)))
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Invoice issuance conflicted with an existing transaction; retry safely")
    for invoice in issued:
        db.refresh(invoice)
    return issued


@router.get("/organizations/{organization_id}/finance/invoices", response_model=list[TradeInvoiceRead])
def list_invoices(organization_id: UUID, seller: bool = False, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_permission(organization_id, user, db, "finance.invoices.read")
    column = TradeInvoice.seller_organization_id if seller else TradeInvoice.buyer_organization_id
    return list(db.scalars(select(TradeInvoice).where(column == organization_id).order_by(TradeInvoice.issued_at.desc()).limit(500)).all())


@router.post("/organizations/{organization_id}/finance/settlements", response_model=SettlementRead, status_code=status.HTTP_201_CREATED)
def create_settlement(organization_id: UUID, payload: SettlementCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_permission(organization_id, user, db, "finance.settlements.manage")
    operator = db.get(Organization, organization_id)
    if operator is None or operator.organization_type != "market_operator":
        raise HTTPException(status_code=422, detail="Settlement batches must belong to a market operator")
    seller = db.get(Organization, payload.seller_organization_id)
    if seller is None or not seller.is_active or seller.organization_type not in {"supplier", "stallholder"}:
        raise HTTPException(status_code=422, detail="Seller organization is invalid")
    invoices = list(db.scalars(
        _operator_invoice_query(organization_id)
        .where(
            TradeInvoice.id.in_(payload.invoice_ids),
            TradeInvoice.seller_organization_id == seller.id,
            TradeInvoice.seller_paid_amount_irr + TradeInvoice.seller_reserved_amount_irr < TradeInvoice.net_payable_irr,
        )
        .with_for_update()
    ).all())
    if len(invoices) != len(set(payload.invoice_ids)):
        raise HTTPException(status_code=409, detail="One or more invoices are unavailable or already settled")
    amounts = [invoice.net_payable_irr - invoice.seller_paid_amount_irr - invoice.seller_reserved_amount_irr for invoice in invoices]
    total = sum(amounts, Decimal(0))
    if total <= 0:
        raise HTTPException(status_code=409, detail="No outstanding seller payable amount")
    batch = SettlementBatch(
        organization_id=organization_id, seller_organization_id=seller.id,
        batch_number="STL-" + uuid4().hex[:12].upper(), total_amount_irr=total, created_by_user_id=user.id,
    )
    db.add(batch)
    db.flush()
    for invoice, amount in zip(invoices, amounts):
        invoice.seller_reserved_amount_irr += amount
        db.add(SettlementLine(settlement_batch_id=batch.id, invoice_id=invoice.id, amount_irr=amount))
    db.add(AuditLog(organization_id=organization_id, actor_user_id=user.id, action="finance.settlement.created", resource_type="settlement_batch", resource_id=str(batch.id)))
    db.commit()
    db.refresh(batch)
    return batch


@router.post("/organizations/{organization_id}/finance/settlements/{batch_id}/payments", response_model=PaymentRead, status_code=status.HTTP_201_CREATED)
def pay_settlement(organization_id: UUID, batch_id: UUID, payload: PaymentCreate, idempotency_key: str = Header(min_length=8, max_length=100, alias="Idempotency-Key"), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_permission(organization_id, user, db, "finance.settlements.manage")
    existing = _existing_payment(
        db, organization_id, idempotency_key,
        direction="outbound", settlement_batch_id=batch_id,
    )
    if existing:
        return existing
    batch = db.scalar(select(SettlementBatch).where(SettlementBatch.id == batch_id, SettlementBatch.organization_id == organization_id).with_for_update())
    if batch is None:
        raise HTTPException(status_code=404, detail="Settlement batch not found")
    if batch.status != "pending" or payload.amount_irr != batch.total_amount_irr:
        raise HTTPException(status_code=409, detail="Payment must exactly match a pending settlement batch")
    settlement_lines = list(db.scalars(
        select(SettlementLine)
        .where(SettlementLine.settlement_batch_id == batch.id)
        .order_by(SettlementLine.id)
    ).all())
    if not settlement_lines or sum((line.amount_irr for line in settlement_lines), Decimal(0)) != batch.total_amount_irr:
        raise HTTPException(status_code=409, detail="Settlement lines do not reconcile to the batch total")

    invoices_by_line = []
    for line in settlement_lines:
        invoice = db.scalar(
            _operator_invoice_query(organization_id, line.invoice_id).with_for_update()
        )
        if (
            invoice is None
            or invoice.seller_organization_id != batch.seller_organization_id
            or invoice.seller_reserved_amount_irr < line.amount_irr
            or line.amount_irr <= 0
        ):
            raise HTTPException(status_code=409, detail="Settlement contains an invoice outside this operator or invalid reserved amount")
        invoices_by_line.append((line, invoice))

    cash = _account(db, organization_id, "1100")
    payable = _account(db, organization_id, "2100")
    journal = _post_journal(db, organization_id, f"Settlement payment {batch.batch_number}", f"settlement-payment:{idempotency_key}", [
        (payable, batch.seller_organization_id, payload.amount_irr, Decimal(0), "Settle seller payable"),
        (cash, None, Decimal(0), payload.amount_irr, "Cash/bank disbursement"),
    ], user)
    payment = FinancePayment(
        organization_id=organization_id, counterparty_organization_id=batch.seller_organization_id,
        settlement_batch_id=batch.id, direction="outbound", amount_irr=payload.amount_irr,
        method=payload.method, reference=payload.reference, idempotency_key=idempotency_key,
        journal_entry_id=journal.id, created_by_user_id=user.id,
    )
    batch.status = "paid"
    db.add(payment)
    for line, invoice in invoices_by_line:
        invoice.seller_reserved_amount_irr -= line.amount_irr
        invoice.seller_paid_amount_irr += line.amount_irr
    db.add(AuditLog(organization_id=organization_id, actor_user_id=user.id, action="finance.settlement.paid", resource_type="settlement_batch", resource_id=str(batch.id)))
    try:
        db.commit()
        db.refresh(payment)
        return payment
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Payment conflicts with an existing idempotent request")


@router.post("/organizations/{organization_id}/finance/invoices/{invoice_id}/payments", response_model=PaymentRead, status_code=status.HTTP_201_CREATED)
def receive_invoice_payment(organization_id: UUID, invoice_id: UUID, payload: PaymentCreate, idempotency_key: str = Header(min_length=8, max_length=100, alias="Idempotency-Key"), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_permission(organization_id, user, db, "finance.payments.manage")
    existing = _existing_payment(
        db, organization_id, idempotency_key,
        direction="inbound", invoice_id=invoice_id,
    )
    if existing:
        return existing
    invoice = db.scalar(select(TradeInvoice).where(TradeInvoice.id == invoice_id, TradeInvoice.market_id.in_(select(Market.id).where(Market.organization_id == organization_id))).with_for_update())
    if invoice is None:
        raise HTTPException(status_code=404, detail="Invoice not found")
    outstanding = invoice.gross_amount_irr - invoice.paid_amount_irr
    if payload.amount_irr > outstanding:
        raise HTTPException(status_code=409, detail="Payment exceeds invoice outstanding amount")
    cash = _account(db, organization_id, "1100")
    receivable = _account(db, organization_id, "1200")
    journal = _post_journal(db, organization_id, f"Buyer receipt for {invoice.invoice_number}", f"invoice-payment:{idempotency_key}", [
        (cash, None, payload.amount_irr, Decimal(0), "Cash/bank receipt"),
        (receivable, invoice.buyer_organization_id, Decimal(0), payload.amount_irr, "Reduce buyer receivable"),
    ], user)
    payment = FinancePayment(
        organization_id=organization_id, counterparty_organization_id=invoice.buyer_organization_id,
        invoice_id=invoice.id, direction="inbound", amount_irr=payload.amount_irr,
        method=payload.method, reference=payload.reference, idempotency_key=idempotency_key,
        journal_entry_id=journal.id, created_by_user_id=user.id,
    )
    invoice.paid_amount_irr += payload.amount_irr
    invoice.status = "paid" if invoice.paid_amount_irr >= invoice.gross_amount_irr else "partially_paid"
    db.add(payment)
    db.add(AuditLog(organization_id=organization_id, actor_user_id=user.id, action="finance.invoice.payment_received", resource_type="trade_invoice", resource_id=str(invoice.id)))
    try:
        db.commit()
        db.refresh(payment)
        return payment
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Payment conflicts with an existing idempotent request")


@router.post("/organizations/{organization_id}/finance/bank-statements/reconcile", response_model=BankReconciliationRead, status_code=status.HTTP_201_CREATED)
def reconcile_statement_line(organization_id: UUID, payload: BankStatementLineCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_permission(organization_id, user, db, "finance.reconciliation.manage")
    if payload.amount_irr == 0:
        raise HTTPException(status_code=422, detail="Statement amount cannot be zero")
    payment = db.scalar(select(FinancePayment).where(
        FinancePayment.organization_id == organization_id,
        FinancePayment.reference == payload.statement_reference,
        FinancePayment.amount_irr == abs(payload.amount_irr),
        FinancePayment.direction == ("inbound" if payload.amount_irr > 0 else "outbound"),
        FinancePayment.status == "confirmed",
    ))
    line = BankReconciliationLine(
        organization_id=organization_id, payment_id=payment.id if payment else None,
        statement_reference=payload.statement_reference, statement_date=payload.statement_date,
        amount_irr=payload.amount_irr, status="matched" if payment else "unmatched",
    )
    db.add(line)
    db.add(AuditLog(organization_id=organization_id, actor_user_id=user.id, action=f"finance.bank_reconciliation.{line.status}", resource_type="bank_reconciliation_line", resource_id=str(line.id)))
    try:
        db.commit()
        db.refresh(line)
        return line
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Statement reference already imported")
