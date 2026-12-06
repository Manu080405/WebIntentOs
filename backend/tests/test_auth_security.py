import pytest
from fastapi import HTTPException
from app.services.auth import hash_password, verify_password, create_access_token, decode_access_token

def test_password_hash_uses_salt_and_verifies():
    first = hash_password("correct horse battery staple")
    second = hash_password("correct horse battery staple")
    assert first != second
    assert verify_password("correct horse battery staple", first)
    assert not verify_password("wrong password", first)

def test_signed_token_round_trip_and_tamper_rejection(monkeypatch):
    monkeypatch.setenv("AUTH_SECRET_KEY", "a-very-long-random-test-secret-value-123456789")
    token = create_access_token(42, "admin")
    assert decode_access_token(token)["sub"] == "42"
    pieces = token.split(".")
    pieces[1] = pieces[1][:-1] + ("A" if pieces[1][-1] != "A" else "B")
    with pytest.raises(HTTPException) as error:
        decode_access_token(".".join(pieces))
    assert error.value.status_code == 401

def test_token_creation_requires_configured_secret(monkeypatch):
    monkeypatch.delenv("AUTH_SECRET_KEY", raising=False)
    with pytest.raises(HTTPException) as error:
        create_access_token(1, "admin")
    assert error.value.status_code == 503
