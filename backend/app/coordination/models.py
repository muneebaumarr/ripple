from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Literal
from uuid import UUID


class Role(StrEnum):
    PATIENT = "patient"
    DONOR = "donor"
    STAFF = "hospital"
    ADMIN = "admin"


@dataclass(frozen=True, slots=True)
class Actor:
    id: UUID
    role: Role
    hospital_id: UUID | None = None
    qualified: bool = False


@dataclass(frozen=True, slots=True)
class Hospital:
    id: UUID
    name: str
    area: str


@dataclass(frozen=True, slots=True)
class DonorProfile:
    id: UUID
    name: str
    email: str
    blood_group_label: str
    location: str
    available: bool
    consent: bool
    ready_for_screening: bool
    recognition: bool = False
    service_record: bool = False

    @property
    def can_receive_outreach(self) -> bool:
        return self.available and self.consent and self.ready_for_screening


class PlanStatus(StrEnum):
    PENDING = "pending_approval"
    APPROVED = "approved"
    REJECTED = "rejected"
    DISPATCHED = "dispatched"
    CLOSED = "closed"


@dataclass(frozen=True, slots=True)
class Plan:
    id: UUID
    request_id: UUID
    donor_id: UUID
    created_at: datetime
    status: PlanStatus = PlanStatus.PENDING
    approved_by: UUID | None = None
    approved_at: datetime | None = None
    channel: str = "in_app"
    template_version: str = "invitation.v1"


class InvitationStatus(StrEnum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    DECLINED = "declined"
    CLOSED = "closed"


@dataclass(frozen=True, slots=True)
class Invitation:
    id: UUID
    plan_id: UUID
    request_id: UUID
    donor_id: UUID
    created_at: datetime
    quantity: int
    status: InvitationStatus = InvitationStatus.PENDING
    appointment: datetime | None = None
    eligibility: Literal["eligible", "ineligible"] | None = None
    eligibility_by: UUID | None = None
    eligibility_at: datetime | None = None
    accepted_at: datetime | None = None
    appointment_scheduled_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class Donation:
    id: UUID
    invitation_id: UUID
    request_id: UUID
    donor_id: UUID
    unit_id: UUID
    verifier_id: UUID
    verified_at: datetime
    donor_name: str | None = None


@dataclass(frozen=True, slots=True)
class Utilization:
    id: UUID
    unit_id: UUID
    request_id: UUID
    verifier_id: UUID
    verified_at: datetime
    gratitude_template_id: str | None = None


@dataclass(frozen=True, slots=True)
class AuditEvent:
    id: UUID
    actor_id: UUID
    action: str
    resource_id: UUID
    created_at: datetime


@dataclass(frozen=True, slots=True)
class CommandReceipt:
    id: UUID
    digest: str
    status: int
    response_json: str
