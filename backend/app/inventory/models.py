from dataclasses import dataclass
from enum import StrEnum
from uuid import UUID

from app.requests.models import BloodComponent


class UnitState(StrEnum):
    AVAILABLE = "available"
    RESERVED = "reserved"
    USED = "used"


@dataclass(frozen=True, slots=True)
class ComponentUnit:
    id: UUID
    hospital_id: UUID
    trace_code: str
    component: BloodComponent
    blood_group_label: str
    state: UnitState = UnitState.AVAILABLE
    reservation_request_id: UUID | None = None
    donation_id: UUID | None = None
