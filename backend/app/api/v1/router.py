from typing import Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel

from app.api.errors import ApiError
from app.coordination.service import WorkflowError
from app.api.v1.workflows import router as workflows
from app.api.v1.agent import router as agent
from app.api.v1.community import router as community
from app.api.v1.dependencies import CurrentActor
from app.coordination.models import Role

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


@router.get("/ready", response_model=HealthResponse, tags=["health"], responses={503: {"model": ApiError}})
def get_readiness(request: Request) -> HealthResponse:
    if not request.app.state.deployment_configured:
        raise WorkflowError(503, "deployment_not_configured", "Deployment prerequisites are unavailable.")
    try:
        store = request.app.state.store
        if hasattr(store, "check_ready"):
            store.check_ready()
        else:
            with store.transaction():
                pass
    except Exception as exc:
        raise WorkflowError(503, "persistence_unavailable", "Persistent storage is unavailable.") from exc
    return HealthResponse(status="ok", service="ripple")


class AccountResponse(BaseModel):
    role: Role


@router.get("/me", response_model=AccountResponse)
def get_account(who: CurrentActor) -> AccountResponse:
    return AccountResponse(role=who.role)


router.include_router(workflows)
router.include_router(agent)
router.include_router(community)
