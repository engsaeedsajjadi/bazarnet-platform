from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.routers.trade import _existing_order


def _item(lot_id, quantity):
    return SimpleNamespace(produce_lot_id=lot_id, quantity_kg=Decimal(quantity))


def _db_for(existing, lines=()):
    db = Mock()
    db.scalar.return_value = existing
    db.scalars.return_value.all.return_value = list(lines)
    return db


def test_order_idempotency_replay_accepts_same_market_and_exact_items():
    buyer_id, market_id, order_id = uuid4(), uuid4(), uuid4()
    lot_a, lot_b = uuid4(), uuid4()
    order = SimpleNamespace(id=order_id, market_id=market_id)
    lines = [
        SimpleNamespace(produce_lot_id=lot_a, quantity_kg=Decimal("10.000")),
        SimpleNamespace(produce_lot_id=lot_b, quantity_kg=Decimal("5.500")),
    ]

    result = _existing_order(
        _db_for(order, lines),
        buyer_id,
        market_id,
        "order-key-001",
        [_item(lot_b, "5.500"), _item(lot_a, "10.000")],
    )

    assert result is order


def test_order_idempotency_replay_rejects_different_market():
    order = SimpleNamespace(id=uuid4(), market_id=uuid4())

    with pytest.raises(HTTPException) as error:
        _existing_order(
            _db_for(order),
            uuid4(),
            uuid4(),
            "order-key-002",
            [_item(uuid4(), "1.000")],
        )

    assert error.value.status_code == 409
    assert "different market" in error.value.detail


def test_order_idempotency_replay_rejects_different_lot_or_quantity():
    market_id, lot_id = uuid4(), uuid4()
    order = SimpleNamespace(id=uuid4(), market_id=market_id)
    lines = [SimpleNamespace(produce_lot_id=lot_id, quantity_kg=Decimal("10.000"))]

    with pytest.raises(HTTPException) as error:
        _existing_order(
            _db_for(order, lines),
            uuid4(),
            market_id,
            "order-key-003",
            [_item(lot_id, "9.000")],
        )

    assert error.value.status_code == 409
    assert "different order payload" in error.value.detail


def test_order_idempotency_returns_none_when_key_is_unused():
    assert _existing_order(
        _db_for(None),
        uuid4(),
        uuid4(),
        "order-key-004",
        [_item(uuid4(), "2.000")],
    ) is None
