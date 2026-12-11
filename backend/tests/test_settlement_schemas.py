from decimal import Decimal
from pydantic import ValidationError
import pytest

from app.settlement_schemas import CommissionRuleWrite, PaymentCreate, SettlementCreate


def test_commission_rate_is_bounded():
    assert CommissionRuleWrite(commission_basis_points=250).commission_basis_points == 250
    with pytest.raises(ValidationError):
        CommissionRuleWrite(commission_basis_points=10000)


def test_payment_requires_positive_integer_rials():
    assert PaymentCreate(amount_irr=Decimal("1000"), method="bank_transfer", reference="TRX-123").amount_irr == 1000
    with pytest.raises(ValidationError):
        PaymentCreate(amount_irr=Decimal("0"), method="bank_transfer", reference="TRX-123")


def test_settlement_requires_at_least_one_invoice():
    with pytest.raises(ValidationError):
        SettlementCreate(seller_organization_id="00000000-0000-0000-0000-000000000001", invoice_ids=[])


def test_full_commission_rate_is_rejected():
    with pytest.raises(ValidationError):
        CommissionRuleWrite(commission_basis_points=10000)
