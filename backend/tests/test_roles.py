from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from api.routes import public_user, require_catalogue_admin
from api.models import AdminUserUpdate, UserResponse


def test_regular_user_cannot_manage_catalogue():
    with pytest.raises(HTTPException) as error:
        require_catalogue_admin(SimpleNamespace(role="user"))

    assert error.value.status_code == 403
    assert error.value.detail == "Administrator role required"


def test_administrator_can_manage_catalogue():
    admin = SimpleNamespace(role="admin")
    assert require_catalogue_admin(admin) is admin


def test_doctor_role_can_be_assigned_but_is_not_admin():
    assert AdminUserUpdate(role="doctor").role == "doctor"
    assert UserResponse(id=1, full_name="Médecin", email="doctor@example.com", role="doctor").role == "doctor"
    with pytest.raises(HTTPException) as error:
        require_catalogue_admin(SimpleNamespace(role="doctor"))
    assert error.value.status_code == 403


def test_public_user_includes_role():
    user = SimpleNamespace(id=7, full_name="Admin Test", email="admin@example.test", role="admin")
    assert public_user(user) == {
        "id": 7,
        "full_name": "Admin Test",
        "email": "admin@example.test",
        "role": "admin",
    }
