from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StrictBool, StringConstraints, model_validator

from app.coordination.models import InvitationStatus, PlanStatus
from app.inventory.models import UnitState
from app.requests.models import BloodComponent, InventoryOutcome, RequestStatus, Urgency

BloodGroup = Literal["O-", "O+", "A-", "A+", "B-", "B+", "AB-", "AB+"]
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Email = Annotated[str, StringConstraints(strip_whitespace=True, max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")]
Quantity = Annotated[int, Field(strict=True, ge=1, le=20)]
TraceCode = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{2,39}$")]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class View(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Page[T](View):
    items: list[T]
    next_cursor: UUID | None = None


class RequestInput(Input):
    hospital_id: UUID
    component: BloodComponent
    blood_group_label: BloodGroup
    quantity: Quantity = 1
    urgency: Urgency = Urgency.ROUTINE


class Verification(Input):
    decision: Literal["verify", "reject"]


class InventoryCheck(Input):
    outcome: Literal["reserve", "release", "unavailable"]
    unit_id: UUID | None = None
    confirmed: StrictBool = False

    @model_validator(mode="after")
    def check_unit(self):
        if (self.outcome == "unavailable") == (self.unit_id is not None):
            raise ValueError("Reserve and release require a unit ID.")
        return self


class ProfileInput(Input):
    name: ShortText
    email: Email
    blood_group_label: BloodGroup
    location: ShortText
    available: bool
    consent: bool
    ready_for_screening: bool
    recognition: bool = False
    service_record: bool = False


class AvailabilityInput(Input):
    available: bool


class ConsentInput(Input):
    opted_in: bool


class ScreeningInput(Input):
    ready_for_screening: bool


class PlanDecision(Input):
    decision: Literal["approve", "reject"]


class InvitationDecision(Input):
    decision: Literal["accept", "decline"]


class AppointmentInput(Input):
    appointment: AwareDatetime


class EligibilityInput(Input):
    decision: Literal["eligible", "ineligible"]


class DonationInput(Input):
    invitation_id: UUID
    trace_code: TraceCode
    confirmed: StrictBool


class UtilizationInput(Input):
    unit_id: UUID
    confirmed: StrictBool


GRATITUDE = {
    "kindness": "Thank you for taking the time to give. Your kindness meant a great deal.",
    "showing_up": "Thank you for showing up for someone you have never met.",
}


class GratitudeInput(Input):
    template_id: Literal["kindness", "showing_up"]


class HospitalView(View):
    id: UUID
    name: str
    area: str


class ProfileView(ProfileInput, View):
    id: UUID


class UnitView(View):
    id: UUID
    component: BloodComponent
    blood_group_label: BloodGroup
    trace_code: str
    state: UnitState
    donation_id: UUID | None = None


class PlanView(View):
    id: UUID
    request_id: UUID
    donor_id: UUID
    donor_name: str
    donor_location: str
    status: PlanStatus
    channel: str
    template_version: str
    created_at: datetime


class CandidateView(View):
    id: UUID
    name: str
    location: str
    blood_group_label: BloodGroup
    exact_group: bool


class NotificationView(View):
    id: UUID
    hospital_name: str
    component: BloodComponent
    urgency: Urgency
    quantity: int
    status: InvitationStatus
    created_at: datetime
    appointment: datetime | None
    collected: bool
    delivery_status: Literal["delivered"] = "delivered"


class StaffInvitationView(NotificationView):
    donor_id: UUID
    request_id: UUID
    eligibility: Literal["eligible", "ineligible"] | None


class RequestView(View):
    id: UUID
    hospital_id: UUID
    hospital_name: str
    component: BloodComponent
    blood_group_label: BloodGroup
    status: RequestStatus
    inventory_outcome: InventoryOutcome
    urgency: Urgency
    quantity: int
    allocated_quantity: int
    utilized_quantity: int
    created_at: datetime
    updated_at: datetime
    progress: Literal["submitted", "verified", "approved", "appointed", "collected", "used", "rejected", "cancelled"]
    outreach_started: bool
    gratitude_available: bool
    gratitude_shared: bool


class StaffRequestView(RequestView):
    allocations: list[UnitView]
    compatible_stock: list[UnitView]
    active_plan: PlanView | None
    active_invitation: StaffInvitationView | None


class CollectionView(View):
    id: UUID
    request_id: UUID
    unit_id: UUID
    verified_at: datetime


class DonorHistoryView(View):
    id: UUID
    hospital_name: str
    component: BloodComponent
    blood_group_label: BloodGroup
    verified_at: datetime
    used_at: datetime | None


class ImpactView(View):
    id: UUID
    hospital_name: str
    component: BloodComponent
    blood_group_label: BloodGroup
    verified_at: datetime
    gratitude: str | None


class UseView(View):
    id: UUID
    request_id: UUID
    unit_id: UUID
    verified_at: datetime


class GratitudeReceipt(View):
    id: UUID


class AuditView(View):
    id: UUID
    action: str
    resource_id: UUID
    created_at: datetime
