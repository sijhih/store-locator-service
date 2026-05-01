import pytest

from app.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_hash_and_verify_password():
    password = "TestPassword123!"
    password_hash = hash_password(password)

    assert password_hash != password
    assert verify_password(password, password_hash) is True


def test_verify_wrong_password_fails():
    password_hash = hash_password("CorrectPassword123!")

    assert verify_password("WrongPassword123!", password_hash) is False


def test_create_and_decode_access_token():
    token = create_access_token(
        user_id="U001",
        email="admin@test.com",
        role="admin",
    )

    payload = decode_access_token(token)

    assert payload["user_id"] == "U001"
    assert payload["email"] == "admin@test.com"
    assert payload["role"] == "admin"
    assert payload["type"] == "access"


def test_decode_invalid_token_fails():
    with pytest.raises(Exception):
        decode_access_token("invalid-token")