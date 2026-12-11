from datetime import datetime, timezone
from uuid import uuid4
from pydantic import ValidationError
import pytest
from app.schemas import ShipmentCreate, ShipmentStatusUpdate, WeighTicketCreate

def test_shipment_requires_timezone_aware_schedule():
    with pytest.raises(ValidationError):
        ShipmentCreate(
            logistics_organization_id=uuid4(),
            vehicle_plate="12الف345",
            planned_at=datetime(2026, 12, 12, 10, 0),
        )

def test_shipment_lifecycle_rejects_unknown_status():
    with pytest.raises(ValidationError):
        ShipmentStatusUpdate(status="returned")

def test_weigh_ticket_can_reference_shipment():
    shipment_id = uuid4()
    ticket = WeighTicketCreate(
        shipment_id=shipment_id,
        vehicle_plate="12الف345",
        gross_kg="1200.000",
        tare_kg="200.000",
        net_kg="1000.000",
    )
    assert ticket.shipment_id == shipment_id
