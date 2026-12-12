from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.routers.auth import register
from app.schemas import RegisterRequest


def registration_payload(**overrides):
    payload = {
        "display_name": "Test Operator",
        "email": "operator@example.com",
        "password": "a-very-long-test-password",
        "organization_name": "Test Organization",
        "organization_slug": "test-organization",
    }
    payload.update(overrides)
    return payload


def test_public_registration_defaults_to_buyer_not_market_operator():
    request = RegisterRequest.model_validate(registration_payload())
    assert request.organization_type == "buyer"


@pytest.mark.parametrize("organization_type", ["buyer", "supplier", "stallholder", "logistics"])
def test_public_registration_allows_operational_organization_types(organization_type):
    request = RegisterRequest.model_validate(
        registration_payload(organization_type=organization_type)
    )
    assert request.organization_type == organization_type


def test_public_registration_rejects_market_operator_organization_type():
    with pytest.raises(ValidationError):
        RegisterRequest.model_validate(
            registration_payload(organization_type="market_operator")
        )


def test_register_handler_defensively_rejects_market_operator_provisioning():
    with pytest.raises(HTTPException) as error:
        register(SimpleNamespace(organization_type="market_operator"), Mock())

    assert error.value.status_code == 403
    assert "platform-admin provisioning" in error.value.detail
