from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4
import pytest
from fastapi import HTTPException
from app.core.dependencies import require_permission
from app.models import User

def test_permission_is_granted_only_after_active_membership_and_role_link():
    organization_id = uuid4()
    user = User(id=uuid4(), is_platform_admin=False)
    membership = SimpleNamespace(id=uuid4())
    db = Mock()
    db.scalar.side_effect = [membership, uuid4()]
    require_permission(organization_id, user, db, "markets.read")
    assert db.scalar.call_count == 2

def test_missing_permission_is_forbidden():
    organization_id = uuid4()
    user = User(id=uuid4(), is_platform_admin=False)
    membership = SimpleNamespace(id=uuid4())
    db = Mock()
    db.scalar.side_effect = [membership, None]
    with pytest.raises(HTTPException) as error:
        require_permission(organization_id, user, db, "markets.write")
    assert error.value.status_code == 403

def test_platform_admin_bypasses_organization_role_lookup():
    user = User(id=uuid4(), is_platform_admin=True)
    db = Mock()
    require_permission(uuid4(), user, db, "markets.write")
    db.scalar.assert_not_called()
