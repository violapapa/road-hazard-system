"""Unversioned operational health endpoint."""

from fastapi import APIRouter, status

from app.application.dto import HealthResponse

router = APIRouter(tags=["system"])


@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Check API health",
)
async def health_check() -> HealthResponse:
    """Confirm that the API process is running and can serve requests."""

    return HealthResponse()
