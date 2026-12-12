from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

class RegisterRequest(BaseModel):
    display_name: str = Field(min_length=2, max_length=160)
    email: EmailStr | None = None
    phone_e164: str | None = Field(default=None, min_length=8, max_length=20)
    password: str = Field(min_length=12, max_length=128)
    organization_name: str = Field(min_length=2, max_length=200)
    organization_slug: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{1,98}[a-z0-9]$", max_length=100)
    organization_type: str = "market_operator"

    @model_validator(mode="after")
    def contact_required(self):
        if not self.email and not self.phone_e164:
            raise ValueError("Email or phone number is required")
        if self.organization_type not in {"market_operator", "stallholder", "supplier", "buyer", "logistics"}:
            raise ValueError("Unsupported organization type")
        return self

class LoginRequest(BaseModel):
    username: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=1, max_length=128)

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int

class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    display_name: str
    email: str | None
    phone_e164: str | None
    is_platform_admin: bool

class OrganizationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    name: str
    slug: str
    organization_type: str
    is_active: bool

class MarketCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    slug: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{1,98}[a-z0-9]$", max_length=100)
    city: str = Field(min_length=2, max_length=120)
    timezone: str = Field(default="Asia/Tehran", max_length=64)

class MarketRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    organization_id: UUID
    name: str
    slug: str
    city: str
    timezone: str
    is_active: bool

class StallCreate(BaseModel):
    code: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=2, max_length=160)
    area_sqm: float | None = Field(default=None, gt=0)

class StallRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    market_id: UUID
    code: str
    name: str
    area_sqm: float | None
    status: str

class LeaseCreate(BaseModel):
    organization_id: UUID
    starts_at: datetime
    ends_at: datetime | None = None

class LeaseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    stall_id: UUID
    organization_id: UUID
    starts_at: datetime
    ends_at: datetime | None
    status: str


from decimal import Decimal
from datetime import date

class LotCreate(BaseModel):
    seller_organization_id: UUID
    product_name: str = Field(min_length=2, max_length=160)
    grade: str | None = Field(default=None, max_length=40)
    origin: str | None = Field(default=None, max_length=120)
    harvest_date: date | None = None
    quantity_kg: Decimal = Field(gt=0, max_digits=14, decimal_places=3)
    unit_price_irr: Decimal = Field(ge=0, max_digits=18, decimal_places=0)

class LotRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    market_id: UUID
    seller_organization_id: UUID
    product_name: str
    grade: str | None
    origin: str | None
    harvest_date: date | None
    quantity_kg: Decimal
    reserved_kg: Decimal
    fulfilled_kg: Decimal
    unit_price_irr: Decimal
    status: str
    created_at: datetime

class OrderItemCreate(BaseModel):
    produce_lot_id: UUID
    quantity_kg: Decimal = Field(gt=0, max_digits=14, decimal_places=3)

class OrderCreate(BaseModel):
    buyer_organization_id: UUID
    items: list[OrderItemCreate] = Field(min_length=1, max_length=50)

class OrderLineRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    produce_lot_id: UUID
    seller_organization_id: UUID
    product_name_snapshot: str
    quantity_kg: Decimal
    unit_price_irr: Decimal
    line_total_irr: Decimal

class OrderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    market_id: UUID
    buyer_organization_id: UUID
    order_number: str
    status: str
    total_amount_irr: Decimal
    created_at: datetime
    updated_at: datetime
    lines: list[OrderLineRead] = Field(default_factory=list)

class OrderStatusUpdate(BaseModel):
    status: str

    @model_validator(mode="after")
    def validate_status(self):
        if self.status not in {"confirmed", "cancelled", "completed"}:
            raise ValueError("Unsupported order transition")
        return self

class WeighTicketCreate(BaseModel):
    shipment_id: UUID | None = None
    vehicle_plate: str = Field(min_length=4, max_length=24)
    gross_kg: Decimal = Field(gt=0, max_digits=14, decimal_places=3)
    tare_kg: Decimal = Field(ge=0, max_digits=14, decimal_places=3)
    net_kg: Decimal = Field(gt=0, max_digits=14, decimal_places=3)

class WeighTicketRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    market_id: UUID
    order_id: UUID
    shipment_id: UUID | None
    ticket_number: str
    vehicle_plate: str
    gross_kg: Decimal
    tare_kg: Decimal
    net_kg: Decimal
    capture_method: str
    device_reference: str | None
    operator_user_id: UUID | None
    captured_at: datetime


class ShipmentCreate(BaseModel):
    logistics_organization_id: UUID
    vehicle_plate: str = Field(min_length=4, max_length=24)
    driver_name: str | None = Field(default=None, max_length=160)
    driver_phone: str | None = Field(default=None, max_length=24)
    planned_at: datetime

    @model_validator(mode="after")
    def planned_at_must_be_timezone_aware(self):
        if self.planned_at.tzinfo is None or self.planned_at.utcoffset() is None:
            raise ValueError("planned_at must include a timezone offset")
        return self

class ShipmentStatusUpdate(BaseModel):
    status: str

    @model_validator(mode="after")
    def validate_status(self):
        if self.status not in {"loading", "in_transit", "delivered", "cancelled"}:
            raise ValueError("Unsupported shipment transition")
        return self

class ShipmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    order_id: UUID
    logistics_organization_id: UUID
    shipment_number: str
    vehicle_plate: str
    driver_name: str | None
    driver_phone: str | None
    status: str
    planned_at: datetime
    dispatched_at: datetime | None
    delivered_at: datetime | None
    created_by_user_id: UUID | None
    created_at: datetime


class InventoryMovementRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    market_id: UUID
    produce_lot_id: UUID
    order_id: UUID | None
    movement_type: str
    quantity_kg: Decimal
    actor_user_id: UUID | None
    created_at: datetime
