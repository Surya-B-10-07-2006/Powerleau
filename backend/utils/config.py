import os
from pathlib import Path
from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings
from typing import Optional, Any

_HERE = Path(__file__).resolve()          # backend/utils/config.py
_BACKEND_DIR = _HERE.parent.parent        # backend/
_ROOT_DIR = _BACKEND_DIR.parent           # project root

class Settings(BaseSettings):
    # App
    PROJECT_NAME: str = "PowerLeau"
    VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False  # Set True only in local dev; controls secure cookie flag
    HOST: str = "127.0.0.1"
    PORT: int = 8000
    FRONTEND_URL: str = "http://localhost:5173"

    # Database
    MONGODB_URL: str = "mongodb://localhost:27017/powerleau"
    DATABASE_NAME: str = "powerleau"

    # Security — JWT_SECRET must be set in .env, at least 32 characters.
    # Optional here so import never crashes; validated at first use in jwt.py.
    JWT_SECRET: Optional[str] = None
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # External AI & Integrations
    GROQ_API_KEY: Optional[str] = None
    GROQ_MODEL: str = "openai/gpt-oss-120b"
    TAVILY_API_KEY: Optional[str] = None
    TWILIO_ACCOUNT_SID: Optional[str] = None
    TWILIO_AUTH_TOKEN: Optional[str] = None
    TWILIO_WHATSAPP_FROM: Optional[str] = "whatsapp:+14155238886"
    TWILIO_WHATSAPP_NUMBER: Optional[str] = None

    # Analysis Configuration
    ANALYSIS_TIMEOUT_SECONDS: int = 300
    FISCAL_YEAR_START_MONTH: int = 1

    # Storage
    BASE_DIR: str = str(_BACKEND_DIR)
    UPLOAD_DIR: str = str(_BACKEND_DIR / "uploads")
    EXPORTS_DIR: str = str(_BACKEND_DIR / "exports" / "generated")

    @field_validator("JWT_SECRET")
    @classmethod
    def validate_jwt_secret(cls, v: Optional[str]) -> Optional[str]:
        # Warn but don't crash at import; jwt.py raises at runtime if unset.
        if v and len(v.strip()) < 32:
            raise ValueError("JWT_SECRET must be at least 32 characters long.")
        return v

    @model_validator(mode="before")
    @classmethod
    def handle_twilio_alias(cls, values: Any) -> Any:
        if isinstance(values, dict):
            num = values.get("TWILIO_WHATSAPP_NUMBER")
            if num and (not values.get("TWILIO_WHATSAPP_FROM") or values.get("TWILIO_WHATSAPP_FROM") == "whatsapp:+14155238886"):
                values["TWILIO_WHATSAPP_FROM"] = num
        return values

    class Config:
        env_file = str(_ROOT_DIR / ".env")
        extra = "ignore"

settings = Settings()

# Ensure critical directories exist
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
os.makedirs(settings.EXPORTS_DIR, exist_ok=True)
