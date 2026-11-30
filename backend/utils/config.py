import os
from pathlib import Path
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

_HERE = Path(__file__).resolve()          # backend/utils/config.py
_BACKEND_DIR = _HERE.parent.parent        # backend/
_ROOT_DIR = _BACKEND_DIR.parent           # project root

# Single source of truth for the default Groq model.
# Override at runtime via GROQ_MODEL in .env.
DEFAULT_GROQ_MODEL = "openai/gpt-oss-120b"


class Settings(BaseSettings):
    # App
    PROJECT_NAME: str = "PowerLeau"
    VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False
    HOST: str = "127.0.0.1"
    PORT: int = 8000
    FRONTEND_URL: str = "http://localhost:5173"

    # Auth & JWT
    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    COOKIE_SECURE: bool = False

    @field_validator("JWT_SECRET")
    @classmethod
    def validate_jwt_secret(cls, v: str) -> str:
        if not v or len(v.strip()) < 32:
            raise ValueError(
                "JWT_SECRET must be set and at least 32 characters long."
            )
        return v

    # Turso (libSQL) Database
    TURSO_DATABASE_URL: Optional[str] = None
    TURSO_AUTH_TOKEN: Optional[str] = None
    MAX_UPLOAD_MB: int = 10

    # External AI & Integrations
    GROQ_API_KEY: Optional[str] = None
    # Model used for all Groq inference calls. Defaults to DEFAULT_GROQ_MODEL.
    # Override in .env: GROQ_MODEL=openai/gpt-oss-120b
    GROQ_MODEL: str = DEFAULT_GROQ_MODEL
    TAVILY_API_KEY: Optional[str] = None

    # Analysis Configuration
    ANALYSIS_TIMEOUT_SECONDS: int = 300
    FISCAL_YEAR_START_MONTH: int = 1

    # Storage
    BASE_DIR: str = str(_BACKEND_DIR)
    UPLOAD_DIR: str = str(_BACKEND_DIR / "uploads")
    EXPORTS_DIR: str = str(_BACKEND_DIR / "exports" / "generated")

    model_config = SettingsConfigDict(
        env_file=str(_ROOT_DIR / ".env"),
        extra="ignore",
    )


settings = Settings()

# Ensure critical directories exist
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
os.makedirs(settings.EXPORTS_DIR, exist_ok=True)
