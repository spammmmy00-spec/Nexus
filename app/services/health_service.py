"""
Health monitoring service.

Checks the three things the MVP spec calls out: API status (trivially ok
if this code is running), database connectivity, and provider
connectivity (where the provider supports a lightweight check).
"""
import logging
import time

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.providers.registry import get_sms_provider
from app.schemas.health import ComponentHealth, HealthResponse

logger = logging.getLogger(__name__)


async def check_health(db: Session) -> HealthResponse:
    components: list[ComponentHealth] = [ComponentHealth(name="api", status="ok")]

    # Database check
    db_start = time.perf_counter()
    try:
        db.execute(text("SELECT 1"))
        components.append(
            ComponentHealth(
                name="database",
                status="ok",
                latency_ms=int((time.perf_counter() - db_start) * 1000),
            )
        )
    except Exception as exc:  # noqa: BLE001 - health checks must not raise
        logger.error("Database health check failed: %s", exc)
        components.append(ComponentHealth(name="database", status="down", detail=str(exc)))

    # Provider check (MediaTel today; loop over registered providers as more are added)
    provider = get_sms_provider()
    p_start = time.perf_counter()
    try:
        healthy, detail = await provider.check_connection()
        components.append(
            ComponentHealth(
                name=f"provider:{provider.name}",
                status="ok" if healthy else "degraded",
                detail=detail,
                latency_ms=int((time.perf_counter() - p_start) * 1000),
            )
        )
    except Exception as exc:  # noqa: BLE001
        logger.error("Provider health check failed: %s", exc)
        components.append(ComponentHealth(name=f"provider:{provider.name}", status="down", detail=str(exc)))

    overall = "ok"
    if any(c.status == "down" for c in components):
        overall = "down"
    elif any(c.status == "degraded" for c in components):
        overall = "degraded"

    return HealthResponse(status=overall, app_name=settings.APP_NAME, components=components)
