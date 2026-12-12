import pytest
from fastapi import HTTPException

from app.routers.reports import _require_counterparty_activity


def test_statement_rejects_counterparty_without_operator_activity():
    with pytest.raises(HTTPException) as error:
        _require_counterparty_activity([], [])
    assert error.value.status_code == 404


def test_statement_accepts_counterparty_with_scoped_invoice():
    _require_counterparty_activity([object()], [])


def test_statement_accepts_counterparty_with_scoped_confirmed_payment():
    _require_counterparty_activity([], [object()])
