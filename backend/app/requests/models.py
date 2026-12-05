from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID


class BloodComponent(StrEnum):
    RED_CELLS = "red_cells"
    PLATELETS = "platelets"
    PLASMA = "plasma"


class RequestStatus(StrEnum):
    SUBMITTED = "submitted"
    VERIFIED = "verified"
    REJECTED = "rejected"
    CANCELLED = "cancelled"
    FULFILLED = "fulfilled"


class InventoryOutcome(StrEnum):
    UNCHECKED = "unchecked"
    RESERVED = "reserved"
    UNAVAILABLE = "unavailable"


class Urgency(StrEnum):
    ROUTINE = "routine"
    SOON = "soon"
    URGENT = "urgent"


@dataclass(frozen=True, slots=True)
class BloodRequest:
    id: UUID
    patient_id: UUID
    hospital_id: UUID
    component: BloodComponent
    blood_group_label: str
    created_at: datetime
    updated_at: datetime
    status: RequestStatus = RequestStatus.SUBMITTED
    inventory_outcome: InventoryOutcome = InventoryOutcome.UNCHECKED
    quantity: int = 1
    urgency: Urgency = Urgency.ROUTINE
