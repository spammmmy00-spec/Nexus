"""
Nexus Communication Engine (NCE) — application entry point.

Run locally with:
    uvicorn app.main:app --reload

Swagger UI: http://127.0.0.1:8000/docs
"""
import logging

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.database import Base, engine
from app.core.logging_config import configure_logging

# Ensure models are imported so Base.metadata knows about every table
# before create_all runs.
import app.models  # noqa: E402,F401

configure_logging()
logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "Provider-agnostic communications engine. MVP: SMS delivery via "
        "MediaTel, with message history, REST API, and health monitoring. "
        "Architecture is modular so Voice, MMS, WhatsApp, Email, Virtual "
        "Numbers, Wallet, Billing, and other channels can plug in later."
    ),
    version="0.1.0",
)


@app.on_event("startup")
def on_startup() -> None:
    logger.info("Starting %s (env=%s, debug=%s)", settings.APP_NAME, settings.APP_ENV, settings.DEBUG)
    # For the MVP we create tables directly for convenience in local dev.
    # Production deployments should rely on Alembic migrations instead
    # (see alembic/ — `alembic upgrade head`) and this call is a no-op
    # once those tables already exist.
    Base.metadata.create_all(bind=engine)
    logger.info("Database ready at %s", settings.DATABASE_URL)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc: RequestValidationError) -> JSONResponse:
    logger.warning("Validation error on %s: %s", request.url.path, exc.errors())
    return JSONResponse(status_code=422, content={"detail": exc.errors()})


@app.get("/", tags=["Root"])
async def root() -> dict:
    return {
        "service": settings.APP_NAME,
        "status": "running",
        "docs": "/docs",
        "api_prefix": settings.API_V1_PREFIX,
    }


app.include_router(api_router, prefix=settings.API_V1_PREFIX)
