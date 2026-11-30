import uuid
from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, EmailStr, Field

from backend.database.repositories import UserRepository
from backend.schemas.user import UserResponse
from backend.security.passwords import hash_password, verify_password
from backend.security.rate_limiter import limiter
from backend.security.tokens import (
    ACCESS_COOKIE_NAME,
    create_access_token,
    get_current_user,
)
from backend.utils.config import settings
from backend.utils.logger import logger

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8)
    name: str = Field(..., min_length=1, max_length=120)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1)


def _set_auth_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=ACCESS_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        secure=settings.COOKIE_SECURE,
        path="/",
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


def _clear_auth_cookie(response: Response) -> None:
    response.delete_cookie(
        key=ACCESS_COOKIE_NAME,
        path="/",
        samesite="lax",
        secure=settings.COOKIE_SECURE,
    )


def _to_user_response(user: Dict[str, Any]) -> UserResponse:
    return UserResponse(
        id=user["id"],
        email=user["email"],
        name=user.get("name") or user.get("email", ""),
        avatar=user.get("avatar") or user.get("picture"),
        role=user.get("role", "user"),
        created_at=str(user.get("created_at", "")),
        settings=user.get("settings"),
    )


@router.post("/register", status_code=status.HTTP_201_CREATED)
@limiter.limit("10/15minutes")
async def register(
    request: Request,
    response: Response,
    payload: RegisterRequest,
):
    normalized_email = str(payload.email).lower().strip()
    clean_name = payload.name.strip()
    if not clean_name:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Name is required.",
        )

    try:
        existing = await UserRepository.get_by_email(normalized_email)
    except Exception as e:
        logger.error("Turso database error in /api/auth/register: %s", e)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database error. Check the Turso URL and token in .env",
        )

    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )

    user_id = str(uuid.uuid4())
    password_hash = hash_password(payload.password)

    try:
        user = await UserRepository.create(
            user_id=user_id,
            email=normalized_email,
            name=clean_name,
            password_hash=password_hash,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e),
        )
    except Exception as e:
        logger.error("Turso database error creating user: %s", e)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database error. Check the Turso URL and token in .env",
        )

    token = create_access_token(user["id"], user["email"])
    _set_auth_cookie(response, token)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": _to_user_response(user),
    }


@router.post("/login")
@limiter.limit("10/15minutes")
async def login(
    request: Request,
    response: Response,
    payload: LoginRequest,
):
    normalized_email = str(payload.email).lower().strip()

    try:
        user = await UserRepository.get_by_email(normalized_email)
    except Exception as e:
        logger.error("Turso database error in /api/auth/login: %s", e)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database error. Check the Turso URL and token in .env",
        )

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    password_hash = user.get("password_hash")
    if not password_hash:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="This account was created with Google. Please register again with email and password.",
        )

    if not verify_password(payload.password, password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    try:
        await UserRepository.update_last_login(user["id"])
    except Exception as e:
        logger.warning("Failed to update last_login_at for %s: %s", user["id"], e)

    token = create_access_token(user["id"], user["email"])
    _set_auth_cookie(response, token)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": _to_user_response(user),
    }


@router.post("/logout")
async def logout(response: Response):
    _clear_auth_cookie(response)
    return {"detail": "Logged out."}


@router.get("/me", response_model=UserResponse)
@limiter.limit("60/minute")
async def get_current_user_profile(
    request: Request,
    user_payload: Dict[str, Any] = Depends(get_current_user),
):
    user_id = user_payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token payload.")

    try:
        user = user_payload.get("user") or await UserRepository.get_by_id(user_id)
    except Exception as e:
        logger.error("Turso database error in /api/auth/me: %s", e)
        raise HTTPException(
            status_code=503,
            detail="Database error. Check the Turso URL and token in .env",
        )
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    return _to_user_response(user)
