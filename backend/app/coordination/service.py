from dataclasses import replace
from datetime import UTC, datetime
from typing import Literal
from uuid import UUID, uuid4

from app.coordination.models import (
    Actor, AuditEvent, Donation, DonorProfile, Invitation, InvitationStatus,
    Plan, PlanStatus, Role, Utilization,
)
from app.inventory.compatibility import potential_match
from app.coordination.gratitude import Gratitude, TemplateId
from app.inventory.models import ComponentUnit, UnitState
from app.ports.repositories import Repositories
from app.requests.models import BloodComponent, BloodRequest, InventoryOutcome, RequestStatus, Urgency


class WorkflowError(Exception):
    def __init__(self, status: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status, self.code = status, code


def require(condition: bool, message: str) -> None:
    if not condition:
        raise WorkflowError(409, "workflow_conflict", message)


def found[T](record: T | None) -> T:
    if record is None:
        raise WorkflowError(404, "not_found", "This record is unavailable.")
    return record


def now() -> datetime:
    return datetime.now(UTC)


class Workflow:
    """Request, stock and coordination operations run inside one repository transaction."""

    def __init__(self, repos: Repositories, actor: Actor) -> None:
        self.repos, self.actor = repos, actor

    def role(self, *allowed: Role) -> None:
        if self.actor.role not in allowed:
            raise WorkflowError(403, "forbidden", "This action is unavailable for your role.")

    def staff(self, *, qualified: bool = False) -> UUID:
        self.role(Role.STAFF)
        if self.actor.hospital_id is None or (qualified and not self.actor.qualified):
            raise WorkflowError(403, "forbidden", "Qualified hospital staff must confirm this action.")
        return self.actor.hospital_id

    def audit(self, action: str, resource_id: UUID) -> None:
        self.repos.audit.save(AuditEvent(uuid4(), self.actor.id, action, resource_id, now()))

    def request(self, request_id: UUID) -> BloodRequest:
        self.role(Role.PATIENT, Role.STAFF)
        if self.actor.role == Role.PATIENT:
            return found(self.repos.requests.get_for_patient(request_id, self.actor.id))
        return found(self.repos.requests.get_for_hospital(request_id, self.staff()))

    def requests(self) -> tuple[BloodRequest, ...]:
        self.role(Role.PATIENT, Role.STAFF)
        if self.actor.role == Role.PATIENT:
            return self.repos.requests.find(lambda item: item.patient_id == self.actor.id)
        hospital = self.staff()
        return self.repos.requests.find(lambda item: item.hospital_id == hospital)

    def staff_request(self, request_id: UUID, *, qualified: bool = False) -> BloodRequest:
        return found(self.repos.requests.get_for_hospital(request_id, self.staff(qualified=qualified)))

    def create_request(self, hospital_id: UUID, component: BloodComponent, blood_group_label: str,
                       quantity: int, urgency: Urgency) -> BloodRequest:
        self.role(Role.PATIENT)
        found(self.repos.hospitals.get(hospital_id))
        time = now()
        request = BloodRequest(uuid4(), self.actor.id, hospital_id, component, blood_group_label, time,
                               time, quantity=quantity, urgency=urgency)
        self.repos.requests.save(request)
        self.audit("request_submitted", request.id)
        return request

    def update_request(self, request: BloodRequest, **changes) -> BloodRequest:
        updated = replace(request, updated_at=now(), **changes)
        self.repos.requests.save(updated)
        return updated

    def verify(self, request_id: UUID, decision: Literal["verify", "reject"]) -> BloodRequest:
        request = self.staff_request(request_id)
        require(request.status == RequestStatus.SUBMITTED, "Only a submitted request can be reviewed.")
        status = RequestStatus.VERIFIED if decision == "verify" else RequestStatus.REJECTED
        self.audit(f"request_{status}", request.id)
        return self.update_request(request, status=status)

    def stock(self, request: BloodRequest | None = None) -> tuple[ComponentUnit, ...]:
        hospital_id = self.staff()
        return self.repos.inventory.find(lambda unit: unit.hospital_id == hospital_id
            and unit.state == UnitState.AVAILABLE and (request is None or (
                unit.component == request.component and potential_match(
                    request.component, unit.blood_group_label, request.blood_group_label))))

    def allocations(self, request: BloodRequest) -> tuple[ComponentUnit, ...]:
        return self.repos.inventory.find(lambda unit: unit.reservation_request_id == request.id)

    @staticmethod
    def verified(request: BloodRequest) -> None:
        require(request.status == RequestStatus.VERIFIED, "Only a verified request can advance.")

    def inventory_check(self, request_id: UUID, outcome: Literal["reserve", "unavailable", "release"],
                        unit_id: UUID | None, confirmed: bool) -> BloodRequest:
        request = self.staff_request(request_id, qualified=outcome == "reserve")
        self.verified(request)
        if outcome == "unavailable":
            require(len(self.allocations(request)) < request.quantity, "The full quantity is already allocated.")
            require(not self.stock(request), "Review suitable inventory before opening outreach.")
            updated = self.update_request(request, inventory_outcome=InventoryOutcome.UNAVAILABLE)
        else:
            unit = found(self.repos.inventory.get_for_hospital(found(unit_id), request.hospital_id))
            if outcome == "reserve":
                require(confirmed, "Staff must confirm this unit is suitable.")
                require(unit in self.stock(request), "This unit is unavailable or outside the screening criteria.")
                require(len(self.allocations(request)) < request.quantity, "The full quantity is already allocated.")
                self.repos.inventory.save(replace(unit, state=UnitState.RESERVED, reservation_request_id=request.id))
                self.close_outreach(request, include_accepted=len(self.allocations(request)) == request.quantity)
                updated = self.update_request(request, inventory_outcome=InventoryOutcome.RESERVED)
            else:
                require(unit.reservation_request_id == request.id and unit.state == UnitState.RESERVED
                        and unit.donation_id is None, "Only an unused stock reservation can be released.")
                self.repos.inventory.save(replace(unit, state=UnitState.AVAILABLE, reservation_request_id=None))
                self.close_outreach(request, include_accepted=False)
                outcome_after_release = InventoryOutcome.RESERVED if self.allocations(request) else InventoryOutcome.UNCHECKED
                updated = self.update_request(request, inventory_outcome=outcome_after_release)
        self.audit(f"inventory_{outcome}", request.id)
        return updated

    def close_outreach(self, request: BloodRequest, *, include_accepted: bool = True) -> None:
        for plan in self.repos.plans.find(lambda item: item.request_id == request.id
                                         and item.status in {PlanStatus.PENDING, PlanStatus.APPROVED}):
            self.repos.plans.save(replace(plan, status=PlanStatus.CLOSED))
        for invitation in self.active_invitations(request):
            if include_accepted or invitation.status == InvitationStatus.PENDING:
                self.repos.invitations.save(replace(invitation, status=InvitationStatus.CLOSED))

    def cancel(self, request_id: UUID) -> BloodRequest:
        request = self.request(request_id)
        require(request.status in {RequestStatus.SUBMITTED, RequestStatus.VERIFIED}, "This request cannot be cancelled.")
        units = self.allocations(request)
        require(all(unit.state == UnitState.RESERVED and unit.donation_id is None for unit in units),
                "A request cannot be cancelled after collection or use.")
        for unit in units:
            self.repos.inventory.save(replace(unit, state=UnitState.AVAILABLE, reservation_request_id=None))
        self.close_outreach(request)
        self.audit("request_cancelled", request.id)
        return self.update_request(request, status=RequestStatus.CANCELLED, inventory_outcome=InventoryOutcome.UNCHECKED)

    def donor(self) -> DonorProfile:
        self.role(Role.DONOR)
        return found(self.repos.donors.get(self.actor.id))

    def save_donor(self, profile: DonorProfile) -> DonorProfile:
        self.role(Role.DONOR)
        if profile.id != self.actor.id:
            raise WorkflowError(403, "forbidden", "This profile belongs to another donor.")
        self.repos.donors.save(profile)
        self.audit("donor_preferences_updated", profile.id)
        return profile

    def active_invitations(self, request: BloodRequest) -> tuple[Invitation, ...]:
        collected = {item.invitation_id for item in self.repos.donations.find(lambda item: item.request_id == request.id)}
        return self.repos.invitations.find(lambda item: item.request_id == request.id
            and item.status in {InvitationStatus.PENDING, InvitationStatus.ACCEPTED} and item.id not in collected)

    def shortage(self, request: BloodRequest) -> None:
        self.verified(request)
        require(request.inventory_outcome == InventoryOutcome.UNAVAILABLE
                and len(self.allocations(request)) < request.quantity and not self.stock(request),
                "Record an inventory shortage before starting outreach.")

    def candidates(self, request: BloodRequest) -> list[DonorProfile]:
        self.shortage(request)
        return self.rank_candidates(request)

    def rank_candidates(self, request: BloodRequest) -> list[DonorProfile]:
        self.staff_request(request.id)
        self.verified(request)
        hospital = found(self.repos.hospitals.get(request.hospital_id))
        contacted = {item.donor_id for item in self.repos.invitations.find(lambda item: item.request_id == request.id)}
        donors = self.repos.donors.find(lambda donor: donor.id not in contacted and donor.can_receive_outreach
            and donor.location.strip().casefold() == hospital.area.casefold()
            and potential_match(request.component, donor.blood_group_label, request.blood_group_label))
        return sorted(donors, key=lambda donor: (donor.blood_group_label != request.blood_group_label, donor.id))

    def create_plan(self, request_id: UUID, candidate_id: UUID | None = None) -> Plan:
        request = self.staff_request(request_id)
        require(not self.active_invitations(request) and not self.repos.plans.find(lambda plan:
            plan.request_id == request.id and plan.status in {PlanStatus.PENDING, PlanStatus.APPROVED}),
            "An outreach attempt is already active.")
        candidates = self.candidates(request)
        candidate = next((donor for donor in candidates if candidate_id is None or donor.id == candidate_id), None)
        require(candidate is not None, "The requested outreach candidate is unavailable.")
        plan = Plan(uuid4(), request.id, found(candidate).id, now())
        self.repos.plans.save(plan)
        self.audit("outreach_proposed", plan.id)
        return plan

    def plan(self, plan_id: UUID) -> Plan:
        self.staff()
        plan = found(self.repos.plans.get(plan_id))
        self.staff_request(plan.request_id)
        return plan

    def plan_decision(self, plan_id: UUID, decision: Literal["approve", "reject"]) -> Plan:
        plan = self.plan(plan_id)
        require(plan.status == PlanStatus.PENDING, "Only a pending plan can be reviewed.")
        if decision == "approve":
            request = self.staff_request(plan.request_id)
            require(any(donor.id == plan.donor_id for donor in self.candidates(request)),
                    "The proposed donor is no longer available for this request.")
            updated = replace(plan, status=PlanStatus.APPROVED, approved_by=self.actor.id, approved_at=now())
        else:
            updated = replace(plan, status=PlanStatus.REJECTED)
        self.repos.plans.save(updated)
        self.audit(f"outreach_{updated.status}", updated.id)
        return updated

    def dispatch(self, plan_id: UUID) -> Invitation:
        plan = self.plan(plan_id)
        request = self.staff_request(plan.request_id)
        require(plan.status == PlanStatus.APPROVED and plan.approved_by is not None, "Approve this plan before sending outreach.")
        require(not self.active_invitations(request)
                and any(donor.id == plan.donor_id for donor in self.candidates(request)),
                "This invitation is already active or the donor is unavailable.")
        invitation = Invitation(uuid4(), plan.id, request.id, plan.donor_id, now(), 1)
        self.repos.invitations.save(invitation)
        self.repos.plans.save(replace(plan, status=PlanStatus.DISPATCHED))
        self.audit("in_app_invitation_created", invitation.id)
        return invitation

    def invitation(self, invitation_id: UUID) -> Invitation:
        self.role(Role.STAFF, Role.DONOR)
        invitation = found(self.repos.invitations.get(invitation_id))
        if self.actor.role == Role.DONOR:
            return found(invitation if invitation.donor_id == self.actor.id else None)
        self.staff_request(invitation.request_id)
        return invitation

    def respond(self, invitation_id: UUID, decision: Literal["accept", "decline"]) -> Invitation:
        self.role(Role.DONOR)
        invitation = self.invitation(invitation_id)
        request = found(self.repos.requests.get(invitation.request_id))
        self.verified(request)
        require(invitation.status == InvitationStatus.PENDING, "This invitation has already been answered or closed.")
        if decision == "accept":
            donor = self.donor()
            require(donor.can_receive_outreach
                    and potential_match(request.component, donor.blood_group_label, request.blood_group_label),
                    "Update your outreach preferences before accepting this invitation.")
        status = InvitationStatus.ACCEPTED if decision == "accept" else InvitationStatus.DECLINED
        return self.update_invitation(invitation, f"invitation_{status}", status=status,
                                      accepted_at=now() if status == InvitationStatus.ACCEPTED else None)

    def update_invitation(self, invitation: Invitation, action: str, **changes) -> Invitation:
        updated = replace(invitation, **changes)
        self.repos.invitations.save(updated)
        self.audit(action, invitation.id)
        return updated

    def accepted(self, invitation_id: UUID, *, qualified: bool = False) -> Invitation:
        self.staff(qualified=qualified)
        invitation = self.invitation(invitation_id)
        request = self.staff_request(invitation.request_id)
        self.verified(request)
        require(invitation.status == InvitationStatus.ACCEPTED and invitation in self.active_invitations(request),
                "Only an active accepted invitation can advance.")
        return invitation

    def close_invitation(self, invitation_id: UUID) -> Invitation:
        self.staff()
        invitation = self.invitation(invitation_id)
        request = self.staff_request(invitation.request_id)
        require(invitation in self.active_invitations(request), "This invitation is no longer active.")
        return self.update_invitation(invitation, "invitation_closed", status=InvitationStatus.CLOSED)

    def schedule(self, invitation_id: UUID, time: datetime) -> Invitation:
        invitation = self.accepted(invitation_id)
        require(time > now(), "Choose a future appointment time.")
        require(not self.repos.invitations.find(lambda item: item.id != invitation.id
            and item.donor_id == invitation.donor_id and item.appointment == time
            and item.status == InvitationStatus.ACCEPTED), "The donor already has an appointment at this time.")
        if invitation.appointment == time:
            return invitation
        return self.update_invitation(invitation, "appointment_scheduled", appointment=time, appointment_scheduled_at=now(),
                                      eligibility=None, eligibility_at=None, eligibility_by=None)

    def eligibility(self, invitation_id: UUID, decision: Literal["eligible", "ineligible"]) -> Invitation:
        invitation = self.accepted(invitation_id, qualified=True)
        require(invitation.appointment is not None, "Schedule the appointment before recording staff eligibility.")
        status = InvitationStatus.CLOSED if decision == "ineligible" else invitation.status
        return self.update_invitation(invitation, "staff_eligibility_recorded", status=status,
            eligibility=decision, eligibility_by=self.actor.id, eligibility_at=now())

    def collect(self, request_id: UUID, invitation_id: UUID, trace_code: str, confirmed: bool) -> Donation:
        request = self.staff_request(request_id, qualified=True)
        invitation = self.accepted(invitation_id, qualified=True)
        require(invitation.request_id == request.id and invitation.eligibility == "eligible"
                and invitation.appointment is not None, "Staff must record eligibility before collection.")
        donor = found(self.repos.donors.get(invitation.donor_id))
        require(confirmed and potential_match(request.component, donor.blood_group_label, request.blood_group_label),
                "Staff must confirm this component is suitable.")
        require(len(self.allocations(request)) < request.quantity, "The full quantity is already allocated.")
        require(not self.repos.inventory.find(lambda item: item.hospital_id == request.hospital_id
                    and item.trace_code.casefold() == trace_code.casefold()), "This trace code is already recorded.")
        item = Donation(uuid4(), invitation.id, request.id, donor.id, uuid4(), self.actor.id, now(), donor_name=donor.name)
        unit = ComponentUnit(item.unit_id, request.hospital_id, trace_code, request.component,
                             donor.blood_group_label, UnitState.RESERVED, request.id, item.id)
        self.repos.donations.save(item)
        self.repos.inventory.save(unit)
        self.audit("collection_verified", item.id)
        self.update_request(request)
        return item

    def use(self, request_id: UUID, unit_id: UUID, confirmed: bool) -> Utilization:
        request = self.staff_request(request_id, qualified=True)
        self.verified(request)
        unit = found(self.repos.inventory.get_for_hospital(unit_id, request.hospital_id))
        require(confirmed and unit.state == UnitState.RESERVED and unit.reservation_request_id == request.id,
                "Confirm use of an unused unit allocated to this request.")
        use = Utilization(uuid4(), unit.id, request.id, self.actor.id, now())
        self.repos.inventory.save(replace(unit, state=UnitState.USED))
        self.repos.utilizations.save(use)
        used = sum(item.state == UnitState.USED for item in self.allocations(request))
        status = RequestStatus.FULFILLED if used == request.quantity else request.status
        if status == RequestStatus.FULFILLED:
            self.close_outreach(request)
        self.update_request(request, status=status)
        self.audit("utilization_verified", use.id)
        return use

    def gratitude(self, request_id: UUID, template_id: TemplateId) -> Gratitude:
        self.role(Role.PATIENT)
        request = self.request(request_id)
        donor_units = {unit.id for unit in self.allocations(request) if unit.donation_id}
        uses = sorted(self.repos.utilizations.find(lambda item: item.unit_id in donor_units), key=lambda item: item.verified_at)
        require(bool(uses), "Gratitude is available after a donor contribution has been used.")
        use = next((item for item in uses if not self.repos.gratitude.get(item.id)), None)
        require(use is not None, "Gratitude has already been submitted for these donations.")
        message = Gratitude(found(use).id, template_id, now())
        self.repos.gratitude.save(message)
        self.audit("gratitude_submitted", message.id)
        return message

    def moderate_gratitude(self, message_id: UUID, decision: Literal["approve", "reject"]) -> Gratitude:
        self.staff()
        use = found(self.repos.utilizations.get(message_id))
        self.staff_request(use.request_id)
        message = found(self.repos.gratitude.get(message_id))
        require(message.status == "pending", "Gratitude has already been reviewed.")
        status = "approved" if decision == "approve" else "rejected"
        updated = replace(message, status=status, reviewed_by=self.actor.id, reviewed_at=now())
        self.repos.gratitude.save(updated)
        self.audit(f"gratitude_{status}", message.id)
        return updated
