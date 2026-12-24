"""Stats endpoint."""

from fastapi import APIRouter, Depends

from app.api.deps import get_stats
from app.models.schemas import StatsResponse
from app.services.stats import StatsService

router = APIRouter()


@router.get("/stats", response_model=StatsResponse)
def get_stats_data(
    stats: StatsService = Depends(get_stats),
) -> StatsResponse:
    return stats.get_stats()
