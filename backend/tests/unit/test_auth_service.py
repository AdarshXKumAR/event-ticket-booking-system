from types import SimpleNamespace
from unittest.mock import MagicMock
import pytest

from app.exceptions.custom_exceptions import ConflictException, UnauthorizedException
from app.schemas.auth import UserLogin, UserRegister
from app.services.auth_service import login_user, register_user


def _mock_db_with_user(existing_user):
    db = MagicMock()
    query_mock = db.query.return_value
    filter_mock = query_mock.filter.return_value
    filter_mock.first.return_value = existing_user
    return db


def test_register_user_hashes_password_and_forces_user_role():
    db = _mock_db_with_user(None)
    payload = UserRegister(
        name="Adarsh",
        email="adarsh@example.com",
        password="Password123!",
    )

    def assign_id(obj):
        obj.id = 1

    db.refresh.side_effect = assign_id

    user = register_user(payload, db)

    assert user.email == "adarsh@example.com"
    assert user.role == "USER"
    assert user.password_hash != "Password123!"
    db.add.assert_called_once()
    db.commit.assert_called_once()


def test_register_user_rejects_duplicate_email():
    existing = SimpleNamespace(id=1, email="adarsh@example.com")
    db = _mock_db_with_user(existing)
    payload = UserRegister(
        name="Adarsh",
        email="adarsh@example.com",
        password="Password123!",
    )

    with pytest.raises(ConflictException, match="already registered"):
        register_user(payload, db)


def test_login_user_returns_jwt_for_valid_credentials():
    from app.core.security import hash_password

    existing = SimpleNamespace(
        id=42,
        name="Adarsh",
        email="adarsh@example.com",
        password_hash=hash_password("Secret123!"),
        role="USER",
    )
    db = _mock_db_with_user(existing)
    payload = UserLogin(email="adarsh@example.com", password="Secret123!")

    result = login_user(payload, db)

    assert result["token_type"] == "bearer"
    assert isinstance(result["access_token"], str)
    assert result["user"].role == "USER"


def test_login_user_rejects_wrong_password():
    from app.core.security import hash_password

    existing = SimpleNamespace(
        id=42,
        name="Adarsh",
        email="adarsh@example.com",
        password_hash=hash_password("Secret123!"),
        role="USER",
    )
    db = _mock_db_with_user(existing)
    payload = UserLogin(email="adarsh@example.com", password="WrongPassword")

    with pytest.raises(UnauthorizedException, match="Invalid email or password"):
        login_user(payload, db)


def test_login_user_rejects_unknown_email():
    db = _mock_db_with_user(None)
    payload = UserLogin(email="missing@example.com", password="Secret123!")

    with pytest.raises(UnauthorizedException, match="Invalid email or password"):
        login_user(payload, db)
