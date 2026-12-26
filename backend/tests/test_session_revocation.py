import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from api.models import PasswordChangeRequest
from api.routes import change_password, get_current_user, get_optional_user, logout
from auth import create_token, hash_password
from database import Base, User


def test_logout_and_password_change_revoke_previous_sessions():
    engine = create_engine('sqlite://')
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        user = User(full_name='Patient', email='patient@example.test', password_hash=hash_password('ancien-test'))
        db.add(user); db.commit(); db.refresh(user)
        token = create_token(user.id, user.session_version)
        assert get_current_user(f'Bearer {token}', db).id == user.id
        logout(user, db)
        with pytest.raises(HTTPException) as error:
            get_current_user(f'Bearer {token}', db)
        assert error.value.status_code == 401
        assert get_optional_user(f'Bearer {token}', db) is None
        renewed = create_token(user.id, user.session_version)
        change_password(PasswordChangeRequest(current_password='ancien-test', new_password='nouveau-test'), user, db)
        with pytest.raises(HTTPException):
            get_current_user(f'Bearer {renewed}', db)
        assert get_current_user(f'Bearer {create_token(user.id, user.session_version)}', db).id == user.id
