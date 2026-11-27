import secrets
import hmac
from fastapi import APIRouter, HTTPException, Depends, status, Request, Response
from backend.schemas.user import UserRegister, UserLogin, UserResponse
from backend.database.repositories import UserRepository
from backend.security.password import hash_password, verify_password
from backend.security.jwt import (
    create_access_token, create_refresh_token,
    verify_token, revoke_token_async, get_current_user
)
from backend.security.rate_limiter import limiter
from backend.utils.config import settings
from typing import Dict, Any

# Dummy hash used to keep verify_password timing constant when user not found
_DUMMY_HASH = hash_password("dummy-constant-timing-placeholder-value")

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

_COOKIE_SECURE = not settings.DEBUG  # True in production (HTTPS)
_ACCESS_MAX_AGE = settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
_REFRESH_MAX_AGE = settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400


def _set_auth_cookies(response: Response, access_token: str, refresh_token: str) -> str:
    """Set HttpOnly token cookies and return a new CSRF token."""
    csrf_token = secrets.token_hex(32)
    response.set_cookie(
        "access_token", access_token,
        httponly=True, secure=_COOKIE_SECURE, samesite="strict",
        max_age=_ACCESS_MAX_AGE, path="/"
    )
    response.set_cookie(
        "refresh_token", refresh_token,
        httponly=True, secure=_COOKIE_SECURE, samesite="strict",
        max_age=_REFRESH_MAX_AGE, path="/api/auth/refresh"
    )
    # CSRF token is readable by JS (not HttpOnly) for double-submit pattern
    response.set_cookie(
        "csrf_token", csrf_token,
        httponly=False, secure=_COOKIE_SECURE, samesite="strict",
        max_age=_ACCESS_MAX_AGE, path="/"
    )
    return csrf_token


def _clear_auth_cookies(response: Response) -> None:
    response.delete_cookie("access_token", path="/")
    response.delete_cookie("refresh_token", path="/api/auth/refresh")
    response.delete_cookie("csrf_token", path="/")


def _verify_csrf(request: Request) -> None:
    """Double-submit CSRF check: header must match cookie."""
    cookie_csrf = request.cookies.get("csrf_token")
    header_csrf = request.headers.get("X-CSRF-Token")
    if not cookie_csrf or not header_csrf or not secrets.compare_digest(cookie_csrf, header_csrf):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="CSRF validation failed.")


async def _build_user_response(user: Dict[str, Any], response: Response) -> Dict[str, Any]:
    access_token = create_access_token({"sub": user["id"], "email": user["email"]})
    refresh_token = create_refresh_token({"sub": user["id"], "email": user["email"]})
    csrf_token = _set_auth_cookies(response, access_token, refresh_token)
    return {
        "csrf_token": csrf_token,
        "user": UserResponse(
            id=user["id"],
            email=user["email"],
            name=user["name"],
            avatar=user.get("avatar"),
            created_at=user["created_at"],
            settings=user.get("settings"),
        ).model_dump(),
    }


@router.post("/register", status_code=status.HTTP_200_OK)
@limiter.limit("5/minute")
async def register(request: Request, response: Response, user_in: UserRegister):
    if await UserRepository.get_by_email(user_in.email):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="An account with this email address already exists.")
    new_user = await UserRepository.create({
        "email": user_in.email,
        "password_hash": hash_password(user_in.password),
        "name": user_in.name,
        "avatar": f"https://api.dicebear.com/7.x/initials/svg?seed={user_in.name}",
        "settings": {"theme": "system"},
    })
    return await _build_user_response(new_user, response)


@router.post("/login", status_code=status.HTTP_200_OK)
@limiter.limit("5/minute")
async def login(request: Request, response: Response, user_in: UserLogin):
    user = await UserRepository.get_by_email(user_in.email)
    # Always run verify_password to prevent timing-based email enumeration.
    # Use a dummy hash when the user doesn't exist so the bcrypt work factor
    # is always paid, making found vs. not-found indistinguishable by timing.
    stored_hash = user.get("password_hash", "") if user else _DUMMY_HASH
    password_ok = verify_password(user_in.password, stored_hash)
    if not user or not password_ok:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="Invalid email or password.")
    return await _build_user_response(user, response)


@router.post("/refresh", status_code=status.HTTP_200_OK)
@limiter.limit("10/minute")
async def refresh(request: Request, response: Response):
    _verify_csrf(request)
    refresh_token = request.cookies.get("refresh_token")
    if not refresh_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="Refresh token missing.")
    payload = verify_token(refresh_token, expected_type="refresh")
    if not payload:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="Invalid or expired refresh token.")
    # Rotate: revoke old refresh token, issue new pair
    await revoke_token_async(refresh_token)
    user = await UserRepository.get_by_id(payload["sub"])
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found.")
    return await _build_user_response(user, response)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(request: Request, response: Response):
    _verify_csrf(request)
    refresh_token = request.cookies.get("refresh_token")
    if refresh_token:
        await revoke_token_async(refresh_token)
    access_token = request.cookies.get("access_token")
    if access_token:
        await revoke_token_async(access_token)
    _clear_auth_cookies(response)


@router.get("/me", response_model=UserResponse)
async def get_current_user_profile(user_payload: Dict[str, Any] = Depends(get_current_user)):
    user_id = user_payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token payload.")
    user = await UserRepository.get_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    return UserResponse(
        id=user["id"],
        email=user["email"],
        name=user.get("name") or user.get("email", ""),
        avatar=user.get("avatar"),
        created_at=user["created_at"],
        settings=user.get("settings"),
    )
