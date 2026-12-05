from datetime import datetime
from json import loads
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Request
from pydantic import BaseModel

from app.agent.models import GOAL, AgentRun, Status
from app.agent.runner import Coordinator
from app.agent.tools import pending_action
from app.api.v1.dependencies import CurrentActor
from app.api.v1.schemas import Input


class Decision(Input):
    decision: Literal["approve", "reject"]


class ApprovalView(BaseModel):
    id: UUID
    kind: str
    summary: str
    status: str
    expires_at: datetime


class EventView(BaseModel):
    id: UUID
    kind: str
    summary: str
    at: datetime
    tool: str | None
    result: dict | None


class CoordinatorView(BaseModel):
    goal: str = GOAL
    provider: Literal["disabled", "scripted", "live"]
    status: Status | Literal["not_started"]
    steps: int
    approval: ApprovalView | None
    events: list[EventView]


def present(coordinator: Coordinator, run: AgentRun | None) -> CoordinatorView:
    provider = coordinator.provider.mode if coordinator.provider else "disabled"
    action = pending_action(run) if run else None
    return CoordinatorView(provider=provider, status=run.status if run else "not_started",
        steps=run.steps if run else 0,
        approval=ApprovalView(id=action.id, kind=action.kind, summary=action.summary, status=action.status,
                              expires_at=action.expires_at) if action else None,
        events=[EventView(id=event.id, kind=event.kind, summary=event.summary, at=event.at, tool=event.tool,
                          result=loads(event.result) if event.result else None)
                for event in run.events] if run else [])


router = APIRouter(prefix="/requests/{request_id}/coordinator", tags=["coordinator"])


@router.get("", response_model=CoordinatorView)
def read(request_id: UUID, request: Request, who: CurrentActor):
    coordinator = request.app.state.coordinator
    return present(coordinator, coordinator.read(who, request_id))


@router.post("/advance", response_model=CoordinatorView)
async def advance(request_id: UUID, request: Request, who: CurrentActor):
    coordinator = request.app.state.coordinator
    return present(coordinator, await coordinator.advance(who, request_id))


@router.post("/actions/{action_id}/decision", response_model=CoordinatorView)
def decide(request_id: UUID, action_id: UUID, request: Request, who: CurrentActor, payload: Decision):
    coordinator = request.app.state.coordinator
    return present(coordinator, coordinator.decision(who, request_id, action_id, payload.decision))
