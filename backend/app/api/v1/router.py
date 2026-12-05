from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from app.api.errors import ApiError
from app.api.v1.workflows import router as workflows

router = APIRouter(
    prefix="/api/v1",
    responses={500: {"model": ApiError}},
)


class HealthResponse(BaseModel):
    status: Literal["ok"]
    service: Literal["ripple"]


@router.get("/health", response_model=HealthResponse, tags=["health"])
def get_health() -> HealthResponse:
    return HealthResponse(status="ok", service="ripple")


router.include_router(workflows)
