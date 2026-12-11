from decimal import Decimal
import pytest
from pydantic import ValidationError
from app.schemas import LotCreate, OrderCreate, OrderStatusUpdate, WeighTicketCreate

def test_lot_schema_preserves_decimal_precision():
    payload = LotCreate(
        seller_organization_id="6c45f6f7-ec6b-4c79-8d37-3f9f8c5a1d10",
        product_name="سیب درختی",
        quantity_kg="1250.375",
        unit_price_irr="420000",
    )
    assert payload.quantity_kg == Decimal("1250.375")
    assert payload.unit_price_irr == Decimal("420000")

def test_order_requires_at_least_one_lot_line():
    with pytest.raises(ValidationError):
        OrderCreate(buyer_organization_id="6c45f6f7-ec6b-4c79-8d37-3f9f8c5a1d10", items=[])

def test_order_transition_schema_rejects_unknown_status():
    with pytest.raises(ValidationError):
        OrderStatusUpdate(status="refunded")

def test_weigh_ticket_rejects_invalid_weight_precision():
    with pytest.raises(ValidationError):
        WeighTicketCreate(vehicle_plate="12الف345", gross_kg="1000.1234", tare_kg="250", net_kg="750.1234")
