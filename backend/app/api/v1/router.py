from typing import Literal

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel

from app.api.errors import ApiError
from app.coordination.service import WorkflowError
from app.api.v1.workflows import router as workflows
from app.api.v1.agent import router as agent
from app.api.v1.community import router as community
from app.api.v1.dependencies import CurrentActor
from app.coordination.models import Role
from app.api.v1.schemas import BloodGroup, Input, ShortText
from app.inventory.models import UnitState
from app.requests.models import BloodComponent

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


class AvailabilitySearch(Input):
    area: ShortText
    blood_group: BloodGroup
    component: BloodComponent


class AvailabilityHospital(BaseModel):
    name: str
    area: str


class AvailabilityResults(BaseModel):
    hospitals: list[AvailabilityHospital]
    fictional_demo: bool


@router.post("/blood-availability", response_model=AvailabilityResults, tags=["availability"])
def blood_availability(payload: AvailabilitySearch, request: Request, response: Response) -> AvailabilityResults:
    response.headers["Cache-Control"] = "no-store"
    area = " ".join(payload.area.casefold().split())
    with request.app.state.store.transaction() as records:
        hospitals = records.hospitals.find(lambda item: area in " ".join(item.area.casefold().split()))
        local_ids = {hospital.id for hospital in hospitals}
        available_ids = {unit.hospital_id for unit in records.inventory.find(
            lambda unit: unit.hospital_id in local_ids and unit.state == UnitState.AVAILABLE
            and unit.component == payload.component and unit.blood_group_label == payload.blood_group
        )}
        matches = [AvailabilityHospital(name=hospital.name, area=hospital.area)
                   for hospital in sorted(hospitals, key=lambda item: (item.name, item.area))
                   if hospital.id in available_ids]
    return AvailabilityResults(hospitals=matches, fictional_demo=request.app.state.fictional_records)


router.include_router(workflows)
router.include_router(agent)
router.include_router(community)
