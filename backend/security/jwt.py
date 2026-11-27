import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any
from jose import jwt, JWTError
from fastapi import HTTPException, Request, status
from backend.utils.config import settings
from backend.utils.logger import logger


def _get_jwt_secret() -> str:
    """Raise a clear runtime error if JWT_SECRET was never configured."""
    secret = settings.JWT_SECRET
    if not secret:
        raise RuntimeError(
            "JWT_SECRET is not set. Add a 32+ character secret to your .env file."
        )
    return secret


def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire, "iat": now, "type": "access", "jti": secrets.token_hex(16)})
    return jwt.encode(to_encode, _get_jwt_secret(), algorithm=settings.JWT_ALGORITHM)


def create_refresh_token(data: Dict[str, Any]) -> str:
    to_encode = data.copy()
    now = datetime.now(timezone.utc)
    expire = now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire, "iat": now, "type": "refresh", "jti": secrets.token_hex(16)})
    return jwt.encode(to_encode, _get_jwt_secret(), algorithm=settings.JWT_ALGORITHM)


def _decode_unverified_jti(token: str) -> Optional[str]:
    try:
        payload = jwt.decode(
            token, _get_jwt_secret(), algorithms=[settings.JWT_ALGORITHM],
            options={"verify_exp": False}
        )
        return payload.get("jti")
    except (JWTError, RuntimeError):
        return None


async def _is_revoked(jti: str) -> bool:
    from backend.database.repositories import RevokedTokenRepository
    return await RevokedTokenRepository.is_revoked(jti)


async def verify_token_async(token: str, expected_type: str = "access") -> Optional[Dict[str, Any]]:
    try:
        payload = jwt.decode(token, _get_jwt_secret(), algorithms=[settings.JWT_ALGORITHM])
        if payload.get("type") != expected_type:
            return None
        jti = payload.get("jti")
        if jti and await _is_revoked(jti):
            return None
        return payload
    except (JWTError, RuntimeError):
        return None


def verify_token(token: str, expected_type: str = "access") -> Optional[Dict[str, Any]]:
    """Sync decode only — revocation checked separately by async callers."""
    try:
        payload = jwt.decode(token, _get_jwt_secret(), algorithms=[settings.JWT_ALGORITHM])
        if payload.get("type") != expected_type:
            return None
        return payload
    except (JWTError, RuntimeError):
        return None


async def revoke_token_async(token: str) -> None:
    jti = _decode_unverified_jti(token)
    if not jti:
        return
    from backend.database.repositories import RevokedTokenRepository
    await RevokedTokenRepository.add(jti)


def _extract_token_from_request(request: Request) -> Optional[str]:
    return request.cookies.get("access_token")


async def get_current_user_optional(request: Request) -> Optional[Dict[str, Any]]:
    token = _extract_token_from_request(request)
    if not token:
        return None
    return await verify_token_async(token)


async def get_current_user(request: Request) -> Dict[str, Any]:
    token = _extract_token_from_request(request)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    payload = await verify_token_async(token)
    if not payload:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired authentication token")
    return payload
