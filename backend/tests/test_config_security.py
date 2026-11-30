from unittest.mock import AsyncMock, MagicMock

import pandas as pd
import pytest
from fastapi import HTTPException
from starlette.requests import Request

from backend.ai.groq_service import GroqReasoningService
from backend.database.turso import TursoDBManager
from backend.processing.engine import AdaptiveComputeEngine
from backend.security.tokens import get_current_user, require_admin
from backend.utils.config import Settings


def _make_request(headers=None):
    raw_headers = [
        (k.lower().encode("latin-1"), v.encode("latin-1"))
        for k, v in (headers or {}).items()
    ]
    return Request({"type": "http", "headers": raw_headers})


def test_jwt_settings_defaults():
    s = Settings(JWT_SECRET="a" * 32)
    assert s.JWT_ALGORITHM == "HS256"
    assert s.ACCESS_TOKEN_EXPIRE_MINUTES == 60
    assert s.COOKIE_SECURE is False


def test_turso_settings_present():
    """Verify that TursoDBManager exists and config has the right fields."""
    s = Settings(
        TURSO_DATABASE_URL="libsql://test.turso.io",
        TURSO_AUTH_TOKEN="tok",
        JWT_SECRET="a" * 32,
    )
    assert s.TURSO_DATABASE_URL == "libsql://test.turso.io"
    assert s.TURSO_AUTH_TOKEN == "tok"
    assert s.MAX_UPLOAD_MB == 10  # default

    # Settings must NOT have AWS / S3 / DynamoDB fields any more
    assert not hasattr(s, "AWS_REGION")
    assert not hasattr(s, "AWS_ACCESS_KEY_ID")
    assert not hasattr(s, "AWS_SECRET_ACCESS_KEY")
    assert not hasattr(s, "S3_BUCKET")
    assert not hasattr(s, "DYNAMODB_TABLE_PREFIX")


@pytest.mark.asyncio
async def test_turso_connect_fails_without_url(monkeypatch):
    """TursoDBManager.connect() must raise with a clear error when TURSO_DATABASE_URL is missing."""
    import backend.database.turso as turso_mod

    monkeypatch.setattr(turso_mod.settings, "TURSO_DATABASE_URL", None)
    monkeypatch.setattr(turso_mod.settings, "TURSO_AUTH_TOKEN", None)
    manager = TursoDBManager()
    with pytest.raises(RuntimeError, match="TURSO_DATABASE_URL"):
        await manager.connect()


@pytest.mark.asyncio
async def test_turso_connect_fails_without_token(monkeypatch):
    """TursoDBManager.connect() must raise with a clear error when TURSO_AUTH_TOKEN is missing."""
    import backend.database.turso as turso_mod

    monkeypatch.setattr(turso_mod.settings, "TURSO_DATABASE_URL", "https://test.turso.io")
    monkeypatch.setattr(turso_mod.settings, "TURSO_AUTH_TOKEN", None)
    manager = TursoDBManager()
    with pytest.raises(RuntimeError, match="TURSO_AUTH_TOKEN"):
        await manager.connect()


@pytest.mark.asyncio
async def test_get_current_user_missing_bearer_token():
    req = _make_request()
    with pytest.raises(HTTPException) as exc:
        await get_current_user(req)
    assert exc.value.status_code == 401


@pytest.mark.asyncio
async def test_get_current_user_revoked_token(monkeypatch):
    import backend.security.firebase_auth as auth_mod

    def _raise_revoked(*args, **kwargs):
        raise firebase_auth.RevokedIdTokenError("revoked")

    monkeypatch.setattr(auth_mod.firebase_auth, "verify_id_token", _raise_revoked)
    req = _make_request({"Authorization": "Bearer fake-revoked-token"})
    with pytest.raises(HTTPException) as exc:
        await get_current_user(req)
    assert exc.value.status_code == 401
    assert "revoked" in exc.value.detail.lower()


@pytest.mark.asyncio
async def test_get_current_user_valid_token_and_admin_check(monkeypatch):
    import backend.security.firebase_auth as auth_mod

    decoded = {
        "uid": "firebase-uid-123",
        "email": "analyst@example.com",
        "name": "Analyst User",
        "picture": "https://example.com/avatar.png",
    }
    mock_verify = MagicMock(return_value=decoded)
    monkeypatch.setattr(auth_mod.firebase_auth, "verify_id_token", mock_verify)

    mock_user = {
        "id": "firebase-uid-123",
        "email": "analyst@example.com",
        "name": "Analyst User",
        "role": "user",
        "created_at": "2026-11-28T00:00:00+00:00",
    }
    monkeypatch.setattr(
        auth_mod.UserRepository,
        "get_or_create_from_firebase",
        AsyncMock(return_value=mock_user),
    )

    req = _make_request({"Authorization": "Bearer valid-id-token"})
    payload = await get_current_user(req)

    assert payload["sub"] == "firebase-uid-123"
    assert payload["email"] == "analyst@example.com"
    assert payload["role"] == "user"
    mock_verify.assert_called_once()
    assert mock_verify.call_args.kwargs.get("check_revoked") is True

    with pytest.raises(HTTPException) as admin_exc:
        await require_admin(payload)
    assert admin_exc.value.status_code == 403

    admin_payload = {**payload, "role": "admin"}
    assert await require_admin(admin_payload) == admin_payload


def test_groq_get_model_fallback(monkeypatch):
    import backend.ai.groq_service as groq_mod
    from backend.utils.config import DEFAULT_GROQ_MODEL

    monkeypatch.setattr(groq_mod.settings, "GROQ_MODEL", "custom/model-v1")
    assert GroqReasoningService.get_model() == "custom/model-v1"

    monkeypatch.setattr(groq_mod.settings, "GROQ_MODEL", "   ")
    assert GroqReasoningService.get_model() == DEFAULT_GROQ_MODEL


def test_adaptive_compute_engine_pandas():
    df = pd.DataFrame({"a": [1, 2, 3], "b": [4, 5, 6]})
    stats = AdaptiveComputeEngine.get_summary_stats(df)
    assert stats["engine_used"] == "pandas"
    assert stats["row_count"] == 3
    assert stats["col_count"] == 2
