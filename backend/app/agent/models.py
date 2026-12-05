from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal
from uuid import UUID

Status = Literal["ready", "running", "approval", "waiting_donor", "waiting_hospital", "complete", "escalated", "error"]
ActionKind = Literal["reserve", "invite", "appointment"]
ActionStatus = Literal["pending", "approved", "rejected", "consumed", "expired", "stale"]


@dataclass(frozen=True, slots=True)
class AgentAction:
    id: UUID
    kind: ActionKind
    arguments: str
    summary: str
    expires_at: datetime
    status: ActionStatus = "pending"
    approved_by: UUID | None = None


@dataclass(frozen=True, slots=True)
class AgentEvent:
    id: UUID
    kind: str
    summary: str
    at: datetime
    tool: str | None = None
    result: str | None = None


@dataclass(frozen=True, slots=True)
class AgentRun:
    id: UUID
    request_id: UUID
    created_at: datetime
    mode: str
    status: Status = "ready"
    steps: int = 0
    actions: tuple[AgentAction, ...] = ()
    events: tuple[AgentEvent, ...] = ()
    observed: tuple[tuple[UUID, str], ...] = ()
    lease_id: UUID | None = None
    lease_until: datetime | None = None


GOAL = "Coordinate the verified request using existing blood inventory first and ask hospital staff to approve critical actions."
