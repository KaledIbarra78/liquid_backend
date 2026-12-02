from fastapi import APIRouter, status

from app.api.schemas import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", status_code=status.HTTP_200_OK, summary="Liveness check")
def health() -> HealthResponse:
    return HealthResponse()
