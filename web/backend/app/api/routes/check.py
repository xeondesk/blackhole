"""Domain checking endpoint."""

from fastapi import APIRouter, Depends

from app.api.deps import get_checker
from app.models.schemas import CheckRequest, CheckResponse
from app.services.checker import CheckerService

router = APIRouter()


@router.post("/check", response_model=CheckResponse)
def check_domains(
    payload: CheckRequest,
    checker: CheckerService = Depends(get_checker),
) -> CheckResponse:
    return checker.check(payload)
