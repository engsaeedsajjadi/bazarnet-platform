from datetime import date, datetime
from decimal import Decimal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, model_validator


class FinanceAccountCreate(BaseModel):
    code: str = Field(min_length=2, max_length=32, pattern=r"^[A-Z0-9._-]+$")
    name: str = Field(min_length=2, max_length=160)
    account_type: str
    normal_balance: str

    @model_validator(mode="after")
    def validate_types(self):
        if self.account_type not in {"asset", "liability", "equity", "revenue", "expense"}:
            raise ValueError("Unsupported account type")
        expected = {"asset": "debit", "expense": "debit", "liability": "credit", "equity": "credit", "revenue": "credit"}
        if self.normal_balance != expected[self.account_type]:
            raise ValueError("Normal balance does not match account type")
        return self


class FinanceAccountRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    organization_id: UUID
    code: str
    name: str
    account_type: str
    normal_balance: str
    is_system: bool
    is_active: bool


class AccountingPeriodCreate(BaseModel):
    code: str = Field(min_length=2, max_length=32)
    starts_on: date
    ends_on: date

    @model_validator(mode="after")
    def validate_dates(self):
        if self.ends_on < self.starts_on:
            raise ValueError("Period end date must not precede start date")
        return self


class AccountingPeriodRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    organization_id: UUID
    code: str
    starts_on: date
    ends_on: date
    status: str
    closed_at: datetime | None
    closed_by_user_id: UUID | None


class JournalLineCreate(BaseModel):
    account_id: UUID
    description: str | None = Field(default=None, max_length=255)
    debit_irr: Decimal = Field(default=Decimal(0), ge=0, max_digits=20, decimal_places=0)
    credit_irr: Decimal = Field(default=Decimal(0), ge=0, max_digits=20, decimal_places=0)

    @model_validator(mode="after")
    def exactly_one_side(self):
        if (self.debit_irr > 0) == (self.credit_irr > 0):
            raise ValueError("Each journal line must have either debit or credit, but not both")
        return self


class JournalCreate(BaseModel):
    accounting_period_id: UUID
    accounting_date: date
    description: str = Field(min_length=3, max_length=500)
    lines: list[JournalLineCreate] = Field(min_length=2, max_length=100)

    @model_validator(mode="after")
    def balanced(self):
        debit = sum((line.debit_irr for line in self.lines), Decimal(0))
        credit = sum((line.credit_irr for line in self.lines), Decimal(0))
        if debit <= 0 or debit != credit:
            raise ValueError("Journal must have equal, positive debit and credit totals")
        return self


class JournalLineRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    account_id: UUID
    description: str | None
    debit_irr: Decimal
    credit_irr: Decimal


class JournalRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    organization_id: UUID
    accounting_period_id: UUID
    entry_number: str
    accounting_date: date
    description: str
    currency: str
    status: str
    reversal_of_id: UUID | None
    created_by_user_id: UUID | None
    posted_at: datetime
    lines: list[JournalLineRead]
