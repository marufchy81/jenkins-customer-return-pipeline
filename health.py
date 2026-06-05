from fastapi import APIRouter
from datetime import datetime
from app.schemas import HealthResponse
from app.config import settings

router = APIRouter()


@router.get("/health", response_model=HealthResponse, summary="Health Check")
async def health_check():
    """Liveness probe — used by Kubernetes / load balancers."""
    return HealthResponse(
        status="healthy",
        version="1.0.0",
        timestamp=datetime.utcnow(),
        environment=settings.ENV,
    )


@router.get("/ready", summary="Readiness Probe")
async def readiness():
    """Readiness probe — indicates service is ready to accept traffic."""
    return {"status": "ready"}
