from uuid import UUID

from app.api.v1.schemas import (
    DonorHistoryView, ImpactView, NotificationView, PlanView, RequestView, StaffInvitationView,
    StaffRequestView, UnitView,
)
from app.coordination.gratitude import GRATITUDE
from app.coordination.models import Donation, Invitation, InvitationStatus, Plan, PlanStatus, Role
from app.coordination.service import Workflow, found
from app.inventory.models import UnitState
from app.requests.models import BloodRequest, RequestStatus


def hospital_name(flow: Workflow, request: BloodRequest) -> str:
    return found(flow.repos.hospitals.get(request.hospital_id)).name


def notification(flow: Workflow, invitation: Invitation) -> NotificationView:
    request = found(flow.repos.requests.get(invitation.request_id))
    return NotificationView(
        id=invitation.id, hospital_name=hospital_name(flow, request),
        component=request.component, urgency=request.urgency, quantity=invitation.quantity,
        status=invitation.status, created_at=invitation.created_at, appointment=invitation.appointment,
        collected=bool(flow.repos.donations.find(lambda item: item.invitation_id == invitation.id)),
    )


def staff_invitation(flow: Workflow, invitation: Invitation) -> StaffInvitationView:
    return StaffInvitationView(
        **notification(flow, invitation).model_dump(), donor_id=invitation.donor_id,
        request_id=invitation.request_id, eligibility=invitation.eligibility,
    )


def plan_view(flow: Workflow, plan: Plan) -> PlanView:
    donor = found(flow.repos.donors.get(plan.donor_id))
    return PlanView(id=plan.id, request_id=plan.request_id, donor_id=plan.donor_id,
        donor_name=donor.name, donor_location=donor.location, status=plan.status, channel=plan.channel,
        template_version=plan.template_version, created_at=plan.created_at)


def request_view(flow: Workflow, request: BloodRequest) -> RequestView:
    units = flow.allocations(request)
    used_quantity = sum(unit.state == UnitState.USED for unit in units)
    donor_units = {unit.id for unit in units if unit.donation_id}
    uses = flow.repos.utilizations.find(lambda item: item.unit_id in donor_units)
    messages = [flow.repos.gratitude.get(use.id) for use in uses]
    active_invitation = next(iter(flow.active_invitations(request)), None)
    outreach_started = bool(flow.repos.invitations.find(lambda item: item.request_id == request.id))
    progress = request.status.value
    if request.status == RequestStatus.FULFILLED:
        progress = "used"
    elif request.status == RequestStatus.VERIFIED:
        if active_invitation:
            progress = "appointed" if active_invitation.status == InvitationStatus.ACCEPTED else "approved"
        elif donor_units:
            progress = "collected"

    data = dict(
        id=request.id, hospital_id=request.hospital_id, hospital_name=hospital_name(flow, request),
        component=request.component, blood_group_label=request.blood_group_label, status=request.status,
        inventory_outcome=request.inventory_outcome, urgency=request.urgency, quantity=request.quantity,
        allocated_quantity=len(units), utilized_quantity=used_quantity, created_at=request.created_at,
        updated_at=request.updated_at, progress=progress, outreach_started=outreach_started,
        gratitude_available=any(message is None for message in messages),
        gratitude_shared=any(message and message.status == "approved" for message in messages),
        gratitude_pending=any(message and message.status == "pending" for message in messages),
        gratitude_rejected=any(message and message.status == "rejected" for message in messages),
    )
    if flow.actor.role != Role.STAFF:
        return RequestView(**data)

    plan = next(iter(flow.repos.plans.find(lambda item: item.request_id == request.id
                                          and item.status in {PlanStatus.PENDING, PlanStatus.APPROVED})), None)
    return StaffRequestView(
        **data, allocations=[UnitView.model_validate(unit) for unit in units],
        compatible_stock=[UnitView.model_validate(unit) for unit in flow.stock(request)[:50]],
        active_plan=plan_view(flow, plan) if plan else None,
        active_invitation=staff_invitation(flow, active_invitation) if active_invitation else None,
    )


def donation_history(flow: Workflow, donation: Donation) -> DonorHistoryView:
    request = found(flow.repos.requests.get(donation.request_id))
    unit = found(flow.repos.inventory.get(donation.unit_id))
    use = next(iter(flow.repos.utilizations.find(lambda item: item.unit_id == unit.id)), None)
    return DonorHistoryView(id=donation.id, hospital_name=hospital_name(flow, request),
        component=unit.component, blood_group_label=unit.blood_group_label,
        verified_at=donation.verified_at, used_at=use.verified_at if use else None)


def impacts(flow: Workflow, donor_id: UUID) -> list[ImpactView]:
    units = {item.unit_id: item for item in flow.repos.donations.find(lambda item: item.donor_id == donor_id)}
    result = []
    for use in flow.repos.utilizations.find(lambda item: item.unit_id in units):
        history = donation_history(flow, units[use.unit_id])
        message = flow.repos.gratitude.get(use.id)
        result.append(ImpactView(id=use.id, hospital_name=history.hospital_name,
            component=history.component, blood_group_label=history.blood_group_label,
            verified_at=use.verified_at,
            gratitude=GRATITUDE[message.template_id] if message and message.status == "approved" else None))
    return result
