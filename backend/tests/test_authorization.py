from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.core.dependencies import require_membership, require_permission
from app.models import User
from app.routers.settlements import _operator_invoice_query


def test_permission_requires_active_membership_and_organization_owned_role():
    organization_id = uuid4()
    user = User(id=uuid4(), is_platform_admin=False)
    membership = SimpleNamespace(id=uuid4())
    db = Mock()
    db.scalar.side_effect = [membership, uuid4()]

    require_permission(organization_id, user, db, "markets.read")

    assert db.scalar.call_count == 2
    membership_query = db.scalar.call_args_list[0].args[0]
    permission_query = db.scalar.call_args_list[1].args[0]
    membership_sql = str(membership_query)
    permission_sql = str(permission_query)

    assert "JOIN organizations" in membership_sql
    assert "organizations.is_active IS true" in membership_sql
    assert "roles.organization_id =" in permission_sql


def test_missing_permission_is_forbidden():
    organization_id = uuid4()
    user = User(id=uuid4(), is_platform_admin=False)
    membership = SimpleNamespace(id=uuid4())
    db = Mock()
    db.scalar.side_effect = [membership, None]

    with pytest.raises(HTTPException) as error:
        require_permission(organization_id, user, db, "markets.write")

    assert error.value.status_code == 403


def test_inactive_organization_cannot_be_accessed_by_platform_admin():
    user = User(id=uuid4(), is_platform_admin=True)
    db = Mock()
    db.scalar.return_value = None

    with pytest.raises(HTTPException) as error:
        require_membership(uuid4(), user, db)

    assert error.value.status_code == 404
    db.scalar.assert_called_once()


def test_platform_admin_bypasses_role_lookup_only_for_existing_active_organization():
    user = User(id=uuid4(), is_platform_admin=True)
    db = Mock()
    db.scalar.return_value = uuid4()

    require_permission(uuid4(), user, db, "markets.write")

    db.scalar.assert_called_once()



def test_settlement_invoice_query_is_scoped_to_the_requesting_market_operator():
    organization_id = uuid4()
    statement = _operator_invoice_query(organization_id)
    sql = str(statement)

    assert "JOIN markets" in sql
    assert "markets.organization_id =" in sql


def test_settlement_invoice_lookup_keeps_invoice_id_inside_operator_scope():
    organization_id = uuid4()
    invoice_id = uuid4()
    statement = _operator_invoice_query(organization_id, invoice_id)
    sql = str(statement)

    assert "markets.organization_id =" in sql
    assert "trade_invoices.id =" in sql
