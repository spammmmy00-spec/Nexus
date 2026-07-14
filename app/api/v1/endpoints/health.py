from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.health import HealthResponse
from app.services.health_service import check_health

# Deliberately NOT behind verify_api_key: load balancers / uptime monitors
# need to hit this without a client API key.
router = APIRouter(prefix="/health", tags=["Health"])


@router.get("", response_model=HealthResponse)
async def health(response: Response, db: Session = Depends(get_db)) -> HealthResponse:
    result = await check_health(db)
    if result.status == "down":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return result
