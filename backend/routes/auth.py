from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, Request

from backend.database.repositories import UserRepository
from backend.schemas.user import UserResponse
from backend.security.firebase_auth import get_current_user
from backend.security.rate_limiter import limiter

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.get("/me", response_model=UserResponse)
@limiter.limit("60/minute")
async def get_current_user_profile(
    request: Request,
    user_payload: Dict[str, Any] = Depends(get_current_user),
):
    user_id = user_payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token payload.")

    user = user_payload.get("user") or await UserRepository.get_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    return UserResponse(
        id=user["id"],
        email=user["email"],
        name=user.get("name") or user.get("email", ""),
        avatar=user.get("avatar"),
        role=user.get("role", "user"),
        created_at=str(user["created_at"]),
        settings=user.get("settings"),
    )
