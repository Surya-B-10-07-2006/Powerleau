from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.utils.config import settings
from backend.utils.logger import logger
from backend.database.connection import db_manager

# Import API Routers
from backend.routes.auth import router as auth_router
from backend.routes.datasets import router as datasets_router
from backend.routes.analysis import router as analysis_router
from backend.routes.intelligence import router as intelligence_router
from backend.routes.exports import router as exports_router
from backend.routes.history import router as history_router
from backend.routes.profile import router as profile_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Initializing PowerLeau backend platform...")

    # ── Startup security gate ─────────────────────────────────────────────────
    jwt_secret = (settings.JWT_SECRET or "").strip()
    if not jwt_secret or len(jwt_secret) < 32:
        raise RuntimeError(
            "FATAL: JWT_SECRET is not set or is shorter than 32 characters. "
            "Set a strong secret in your .env file before starting."
        )

    # ── Optional-key warnings (all environments) ─────────────────────────────
    if not (settings.GROQ_API_KEY or "").strip():
        logger.warning(
            "GROQ_API_KEY is not configured. AI narrative synthesis and Q&A will "
            "use deterministic fallbacks. Set GROQ_API_KEY in .env to enable Groq."
        )
    if not (settings.TAVILY_API_KEY or "").strip():
        logger.warning(
            "TAVILY_API_KEY is not configured. Web intelligence enrichment will be "
            "skipped. Set TAVILY_API_KEY in .env to enable Tavily search."
        )

    await db_manager.connect()

    # ── Lightweight Groq config check (key presence + model name only) ────────
    try:
        from backend.ai.groq_service import GroqReasoningService
        GroqReasoningService.validate_configuration()
    except ImportError as e:
        logger.error(f"Groq service import error: {e}")

    yield
    # Shutdown
    logger.info("Shutting down PowerLeau backend platform...")
    await db_manager.disconnect()

from slowapi.errors import RateLimitExceeded
from slowapi import _rate_limit_exceeded_handler
from backend.security.rate_limiter import limiter

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="PowerLeau — Verified Intelligence for Descriptive, Diagnostic, Predictive & Prescriptive Analytics",
    lifespan=lifespan
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS configuration — explicit origins only; wildcard + credentials is invalid
_allowed_origins = [
    "http://localhost:5173",
    "http://localhost:5174",
    "http://localhost:3000",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:5174",
    "http://127.0.0.1:3000",
]
# Also include FRONTEND_URL from .env if it differs
if settings.FRONTEND_URL and settings.FRONTEND_URL not in _allowed_origins:
    _allowed_origins.append(settings.FRONTEND_URL)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global Exception Handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled server exception on {request.url.path}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal analytical processing exception occurred. Please review telemetry."}
    )

# Register Routers
app.include_router(auth_router)
app.include_router(datasets_router)
app.include_router(analysis_router)
app.include_router(intelligence_router)
app.include_router(exports_router)
app.include_router(history_router)
app.include_router(profile_router)

@app.get("/api/health")
async def health_check():
    from backend.ai.groq_service import GroqReasoningService
    return {
        "status": "healthy",
        "platform": "PowerLeau",
        "version": settings.VERSION,
        "database_connected": db_manager.is_connected,
        "groq_configured": bool(settings.GROQ_API_KEY),
        "groq_model": GroqReasoningService.get_model(),
        "tavily_configured": bool(settings.TAVILY_API_KEY)
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=True,
        reload_dirs=["backend"],
        reload_delay=1.0,
        reload_excludes=[
            "backend/tests/**",
            "backend/uploads/**",
            "backend/exports/generated/**",
            "**/__pycache__/**",
        ],
    )
