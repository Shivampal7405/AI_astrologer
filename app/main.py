import logging
import logging.handlers
import os
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import router
from app.api.responses import error_response
from app.config import settings
from app.middleware.request_tracing import RequestTracingMiddleware, RequestIdFilter


def _setup_logging() -> None:
    os.makedirs(settings.LOG_DIR, exist_ok=True)

    fmt = logging.Formatter(
        fmt="%(asctime)s  %(levelname)-8s  [%(request_id)s]  %(name)s  %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    log_filter = RequestIdFilter()

    # Console — INFO+
    console = logging.StreamHandler()
    console.setLevel(logging.INFO)
    console.setFormatter(fmt)
    console.addFilter(log_filter)

    # Main log — all INFO+ logs, 10 MB × 5 backups (filename from LOG_FILE in .env)
    app_file = logging.handlers.RotatingFileHandler(
        filename=os.path.join(settings.LOG_DIR, settings.LOG_FILE),
        maxBytes=10 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8",
    )
    app_file.setLevel(logging.INFO)
    app_file.setFormatter(fmt)
    app_file.addFilter(log_filter)

    # Error log — ERROR+ only, 10 MB × 3 backups (filename from ERROR_LOG_FILE in .env)
    error_file = logging.handlers.RotatingFileHandler(
        filename=os.path.join(settings.LOG_DIR, settings.ERROR_LOG_FILE),
        maxBytes=10 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )
    error_file.setLevel(logging.ERROR)
    error_file.setFormatter(fmt)
    error_file.addFilter(log_filter)

    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.addFilter(log_filter)
    root.handlers.clear()
    root.addHandler(console)
    root.addHandler(app_file)
    root.addHandler(error_file)


_setup_logging()
logger = logging.getLogger("kundali.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("=" * 60)
    logger.info("  Kundali Intelligence API — Starting Up")
    logger.info("=" * 60)

    # Critical startup checks
    if not settings.OPENAI_API_KEY:
        raise RuntimeError(
            "OPENAI_API_KEY is not set. "
            "Add it to your .env file or set it as an environment variable before starting the server."
        )
    logger.info("OpenAI API key ........... ✓ configured")

    # Optional Redis — degrade gracefully if unavailable
    if settings.REDIS_URL:
        from app.core.redis_client import get_redis
        redis = await get_redis()
        if redis:
            logger.info("Redis ..................... ✓ connected (%s)", settings.REDIS_URL)
        else:
            logger.warning(
                "Redis ..................... ✗ unreachable — falling back to file-based storage"
            )
    else:
        logger.info("Redis ..................... – not configured (file-based storage active)")

    logger.info("=" * 60)

    yield  # Application runs here

    # Graceful shutdown
    logger.info("Kundali Intelligence API — Shutting Down")

    from app.core.redis_client import close_redis
    await close_redis()

    from app.utils.geocode import close_geocode_client
    await close_geocode_client()

    logger.info("Shutdown complete.")


def create_app() -> FastAPI:
    app = FastAPI(
        title="Kundali Intelligence API",
        version="1.0.0",
        description=(
            "AI-powered Vedic Astrology platform. "
            "Combines deterministic Swiss Ephemeris calculations with "
            "persona-driven LLM interpretation across 5 specialist astrologers."
        ),
        contact={"name": "Kundali Intelligence", "email": "support@kundali.ai"},
        license_info={"name": "Private"},
        lifespan=lifespan,
    )

    app.add_middleware(RequestTracingMiddleware)

    from app.middleware.rate_limiting import RateLimitingMiddleware
    app.add_middleware(RateLimitingMiddleware, limit=60, window_seconds=60)

    # Set ALLOWED_ORIGINS env var to a comma-separated list of trusted domains.
    # Example: ALLOWED_ORIGINS=https://app.kundali.ai,https://staging.kundali.ai
    _origins_env = os.getenv("ALLOWED_ORIGINS", "*")
    _allowed_origins = [o.strip() for o in _origins_env.split(",") if o.strip()]
    _allow_credentials = "*" not in _allowed_origins  # credentials require explicit origins
    app.add_middleware(
        CORSMiddleware,
        allow_origins=_allowed_origins,
        allow_credentials=_allow_credentials,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    from app.api.error_handlers import register_error_handlers
    register_error_handlers(app)

    app.include_router(router, prefix="/api/v1", tags=["Kundali Intelligence"])

    return app


app = create_app()
