"""Health endpoint."""

from fastapi import APIRouter, Depends

from app.api.deps import get_settings
from app.models.schemas import HealthResponse
from app.settings import WebSettings

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def health(settings: WebSettings = Depends(get_settings)) -> HealthResponse:
    repo_ready = (settings.repo_root / "data").is_dir() and (
        settings.repo_root / "extensions"
    ).is_dir()
    return HealthResponse(
        status="ok",
        version=settings.app_version,
        repo_ready=repo_ready,
    )
