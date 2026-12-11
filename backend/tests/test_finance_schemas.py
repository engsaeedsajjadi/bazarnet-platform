from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.finance_schemas import FinanceAccountCreate, JournalCreate, JournalLineCreate


def test_journal_requires_balanced_positive_totals():
    payload = JournalCreate(
        accounting_period_id=uuid4(),
        accounting_date="2026-12-11",
        description="Initial cash deposit",
        lines=[
            JournalLineCreate(account_id=uuid4(), debit_irr=Decimal("1000")),
            JournalLineCreate(account_id=uuid4(), credit_irr=Decimal("1000")),
        ],
    )
    assert sum(line.debit_irr for line in payload.lines) == sum(line.credit_irr for line in payload.lines)


def test_journal_rejects_unbalanced_totals():
    with pytest.raises(ValidationError):
        JournalCreate(
            accounting_period_id=uuid4(),
            accounting_date="2026-12-11",
            description="Unbalanced journal",
            lines=[
                JournalLineCreate(account_id=uuid4(), debit_irr=Decimal("1000")),
                JournalLineCreate(account_id=uuid4(), credit_irr=Decimal("999")),
            ],
        )


def test_journal_line_rejects_both_debit_and_credit():
    with pytest.raises(ValidationError):
        JournalLineCreate(account_id=uuid4(), debit_irr=Decimal("100"), credit_irr=Decimal("100"))


def test_account_normal_balance_must_match_account_type():
    with pytest.raises(ValidationError):
        FinanceAccountCreate(code="1000", name="Cash", account_type="asset", normal_balance="credit")


def test_account_accepts_valid_asset_account():
    account = FinanceAccountCreate(code="1000", name="Cash", account_type="asset", normal_balance="debit")
    assert account.normal_balance == "debit"
