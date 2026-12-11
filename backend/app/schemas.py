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
