from typing import Optional

from pydantic import BaseModel


class ComponentHealth(BaseModel):
    name: str
    status: str  # "ok" | "degraded" | "down"
    detail: Optional[str] = None
    latency_ms: Optional[int] = None


class HealthResponse(BaseModel):
    status: str  # "ok" | "degraded" | "down"
    app_name: str
    components: list[ComponentHealth]
