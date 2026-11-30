import os
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient
from jose import jwt

# Ensure JWT_SECRET is set for tests before importing app
os.environ.setdefault("JWT_SECRET", "test-secret-key-at-least-32-characters-long!!")

from backend.main import app
from backend.security.passwords import hash_password, verify_password
from backend.security.rate_limiter import limiter
from backend.utils.config import settings


def test_password_hashing_round_trip():
    plain = "SuperSecret123!"
    hashed = hash_password(plain)
    assert hashed != plain
    assert verify_password(plain, hashed) is True
    assert verify_password("WrongPassword", hashed) is False


def test_register_and_login_success():
    limiter.reset()
    stored_users = {}

    async def mock_get_by_email(email: str):
        return stored_users.get(email.lower().strip())

    async def mock_get_by_id(user_id: str):
        for u in stored_users.values():
            if u["id"] == user_id:
                return u
        return None

    async def mock_create(user_id: str, email: str, name: str, password_hash: str, role: str = "user", provider: str = "password"):
        user = {
            "id": user_id,
            "email": email.lower().strip(),
            "name": name,
            "password_hash": password_hash,
            "role": role,
            "provider": provider,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "settings": {},
        }
        stored_users[user["email"]] = user
        return user

    with (
        patch("backend.routes.auth.UserRepository.get_by_email", side_effect=mock_get_by_email),
        patch("backend.routes.auth.UserRepository.create", side_effect=mock_create),
        patch("backend.routes.auth.UserRepository.update_last_login", new_callable=AsyncMock),
        patch("backend.security.tokens.UserRepository.get_by_id", side_effect=mock_get_by_id),
    ):
        client = TestClient(app)

        # Register
        res = client.post(
            "/api/auth/register",
            json={"email": "Alice@Example.com", "password": "Password123!", "name": "Alice"},
        )
        assert res.status_code == 201
        assert "access_token" in res.cookies

        # Duplicate email
        dup = client.post(
            "/api/auth/register",
            json={"email": "alice@example.com", "password": "Password123!", "name": "Alice"},
        )
        assert dup.status_code == 409

        # Wrong password
        bad = client.post(
            "/api/auth/login",
            json={"email": "alice@example.com", "password": "WrongPassword!"},
        )
        assert bad.status_code == 401

        # Login success
        ok = client.post(
            "/api/auth/login",
            json={"email": "alice@example.com", "password": "Password123!"},
        )
        assert ok.status_code == 200
        assert "access_token" in ok.cookies

        # Protected route /api/auth/me with cookie
        me = client.get("/api/auth/me")
        assert me.status_code == 200
        assert me.json()["email"] == "alice@example.com"


def test_protected_route_without_cookie_returns_401():
    client = TestClient(app)
    res = client.get("/api/auth/me")
    assert res.status_code == 401


def test_expired_token_returns_401():
    expired_payload = {
        "sub": "user-123",
        "email": "alice@example.com",
        "iat": int((datetime.now(timezone.utc) - timedelta(hours=2)).timestamp()),
        "exp": int((datetime.now(timezone.utc) - timedelta(hours=1)).timestamp()),
    }
    expired_token = jwt.encode(
        expired_payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM
    )
    client = TestClient(app)
    res = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    )
    assert res.status_code == 401


def test_rate_limiting_on_login():
    limiter.reset()
    with patch("backend.routes.auth.UserRepository.get_by_email", new_callable=AsyncMock, return_value=None):
        client = TestClient(app)
        statuses = []
        for _ in range(11):
            r = client.post(
                "/api/auth/login",
                json={"email": "ratelimit@example.com", "password": "Password123!"},
            )
            statuses.append(r.status_code)
        assert 429 in statuses
