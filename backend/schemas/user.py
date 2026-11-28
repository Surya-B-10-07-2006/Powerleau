from pydantic import BaseModel, EmailStr
from typing import Optional, Dict, Any


class UserUpdate(BaseModel):
    name: Optional[str] = None
    avatar: Optional[str] = None
    settings: Optional[Dict[str, Any]] = None


class UserResponse(BaseModel):
    id: str
    email: EmailStr
    name: str
    avatar: Optional[str] = None
    role: Optional[str] = "user"
    created_at: str
    settings: Optional[Dict[str, Any]] = None
