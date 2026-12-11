
from datetime import date
from decimal import Decimal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, model_validator


class CommissionRuleWrite(BaseModel):
    commission_basis_points: int = Field(ge=0, le=9999)
    is_active: bool = True


class CommissionRuleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    market_id: UUID
    commission_basis_points: int
    is_active: bool


class TradeInvoiceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    market_id: UUID
    order_id: UUID
    buyer_organization_id: UUID
    seller_organization_id: UUID
    invoice_number: str
    gross_amount_irr: Decimal
    commission_irr: Decimal
    net_payable_irr: Decimal
    paid_amount_irr: Decimal
    seller_paid_amount_irr: Decimal
    seller_reserved_amount_irr: Decimal
    commission_basis_points: int
    status: str
    journal_entry_id: UUID


class SettlementCreate(BaseModel):
    seller_organization_id: UUID
    invoice_ids: list[UUID] = Field(min_length=1, max_length=200)


class SettlementRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    organization_id: UUID
    seller_organization_id: UUID
    batch_number: str
    total_amount_irr: Decimal
    status: str


class PaymentCreate(BaseModel):
    amount_irr: Decimal = Field(gt=0, max_digits=20, decimal_places=0)
    method: str = Field(min_length=2, max_length=30)
    reference: str = Field(min_length=3, max_length=120)


class PaymentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    organization_id: UUID
    counterparty_organization_id: UUID
    invoice_id: UUID | None
    settlement_batch_id: UUID | None
    direction: str
    amount_irr: Decimal
    method: str
    reference: str
    status: str
    journal_entry_id: UUID


class BankStatementLineCreate(BaseModel):
    statement_reference: str = Field(min_length=3, max_length=120)
    statement_date: date
    amount_irr: Decimal


class BankReconciliationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    organization_id: UUID
    payment_id: UUID | None
    statement_reference: str
    statement_date: date
    amount_irr: Decimal
    status: str
