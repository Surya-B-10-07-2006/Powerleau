import asyncio
from typing import Any, Dict, Optional

from fastapi import Depends, HTTPException, Request, status
from firebase_admin import auth as firebase_auth

from backend.database.firestore import UserRepository, db_manager
from backend.utils.logger import logger


def _extract_bearer_token(request: Request) -> Optional[str]:
    auth_header = request.headers.get("Authorization", "")
    if not auth_header:
        return None
    parts = auth_header.split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    token = parts[1].strip()
    return token or None


async def verify_firebase_id_token(token: str) -> Dict[str, Any]:
    """Verify a Firebase ID token with revocation checking enabled."""
    app = db_manager.app
    return await asyncio.to_thread(
        firebase_auth.verify_id_token,
        token,
        app=app,
        check_revoked=True,
        clock_skew_seconds=60,
    )


async def get_current_user(request: Request) -> Dict[str, Any]:
    token = _extract_bearer_token(request)
    if not token:
        logger.warning("Auth rejected: Missing Bearer token on request to %s", request.scope.get("path", "<unknown>"))
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Missing Bearer token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        decoded_token = await verify_firebase_id_token(token)
    except firebase_auth.RevokedIdTokenError as e:
        logger.warning("Firebase ID token rejected (RevokedIdTokenError): %s", e)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session has been revoked. Please sign in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except firebase_auth.ExpiredIdTokenError as e:
        logger.warning("Firebase ID token rejected (ExpiredIdTokenError): %s", e)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token has expired.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except Exception as e:
        # Detect transient network errors from the Firebase token verification host.
        # google.auth.exceptions.TransportError / firebase_admin raises these as
        # generic exceptions whose message contains the failing host URL.
        err_str = str(e)
        err_type = type(e).__name__
        _network_signals = (
            "unavailable",
            "transporterror",
            "connectionerror",
            "timeout",
            "networkerror",
            "connection refused",
            "failed to establish",
            "name or service not known",
        )
        if any(sig in err_str.lower() or sig in err_type.lower() for sig in _network_signals):
            # Extract host from error message for diagnostics (safe — no token data exposed)
            import re as _re
            _host_match = _re.search(r"https?://([^\s/\"']+)", err_str)
            _failed_host = _host_match.group(1) if _host_match else "unknown host"
            logger.error(
                "Firebase token verification failed due to a network error (host: %s, %s): %s",
                _failed_host,
                err_type,
                e,
            )
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=(
                    "Authentication service is temporarily unavailable. "
                    "Please retry in a moment."
                ),
            )
        logger.warning("Firebase ID token verification failed (%s): %s", err_type, e)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        user = await UserRepository.get_or_create_from_firebase(decoded_token)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )

    return {
        "sub": user["id"],
        "uid": user["id"],
        "email": user["email"],
        "name": user.get("name", ""),
        "role": user.get("role", "user"),
        "user": user,
    }


async def get_current_user_optional(request: Request) -> Optional[Dict[str, Any]]:
    token = _extract_bearer_token(request)
    if not token:
        return None
    try:
        return await get_current_user(request)
    except HTTPException:
        return None


async def require_admin(
    user_payload: Dict[str, Any] = Depends(get_current_user),
) -> Dict[str, Any]:
    if user_payload.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator privileges required.",
        )
    return user_payload
