from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.routers.settlements import _existing_payment


def test_idempotent_payment_replay_requires_same_invoice_and_direction():
    organization_id = uuid4()
    invoice_id = uuid4()
    payment = SimpleNamespace(
        direction="inbound",
        invoice_id=invoice_id,
        settlement_batch_id=None,
    )
    db = Mock()
    db.scalar.return_value = payment

    assert _existing_payment(
        db, organization_id, "invoice-key-001",
        direction="inbound", invoice_id=invoice_id,
    ) is payment


def test_idempotency_key_cannot_replay_payment_for_another_invoice():
    payment = SimpleNamespace(
        direction="inbound",
        invoice_id=uuid4(),
        settlement_batch_id=None,
    )
    db = Mock()
    db.scalar.return_value = payment

    with pytest.raises(HTTPException) as error:
        _existing_payment(
            db, uuid4(), "invoice-key-002",
            direction="inbound", invoice_id=uuid4(),
        )

    assert error.value.status_code == 409


def test_idempotency_key_cannot_replay_settlement_payment_as_invoice_receipt():
    payment = SimpleNamespace(
        direction="outbound",
        invoice_id=None,
        settlement_batch_id=uuid4(),
    )
    db = Mock()
    db.scalar.return_value = payment

    with pytest.raises(HTTPException) as error:
        _existing_payment(
            db, uuid4(), "shared-payment-key",
            direction="inbound", invoice_id=uuid4(),
        )

    assert error.value.status_code == 409


def test_idempotent_settlement_replay_requires_same_batch():
    batch_id = uuid4()
    payment = SimpleNamespace(
        direction="outbound",
        invoice_id=None,
        settlement_batch_id=batch_id,
    )
    db = Mock()
    db.scalar.return_value = payment

    assert _existing_payment(
        db, uuid4(), "settlement-key-001",
        direction="outbound", settlement_batch_id=batch_id,
    ) is payment
