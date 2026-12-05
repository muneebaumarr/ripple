from dataclasses import replace
from datetime import UTC
from uuid import UUID

from fastapi import APIRouter, Request

from app.api.v1.dependencies import CurrentActor, Key, Limit, command, page, query
from app.api.v1.schemas import (
    AppointmentInput, AuditView, AvailabilityInput, CandidateView, CollectionView, ConsentInput,
    DonationInput, DonorHistoryView, EligibilityInput, GratitudeInput, GratitudeReceipt, HospitalView,
    ImpactView, InventoryCheck, InvitationDecision, NotificationView, Page, PlanDecision, PlanView,
    ProfileInput, ProfileView, RequestInput, RequestView, ScreeningInput, StaffInvitationView,
    StaffRequestView, UnitView, UseView, UtilizationInput, Verification,
)
from app.api.v1.views import donation_history, impacts, notification, plan_view, request_view, staff_invitation
from app.coordination.models import DonorProfile, Role
from app.coordination.service import Workflow, found

router = APIRouter()


@router.get("/hospitals", response_model=Page[HospitalView], tags=["requests"])
def hospitals(request: Request, who: CurrentActor, cursor: UUID | None = None, limit: Limit = 20):
    return query(request, who, lambda flow: page([HospitalView.model_validate(item)
        for item in flow.repos.hospitals.find(lambda item: True)], cursor, limit))


@router.post("/requests", response_model=RequestView, status_code=201, tags=["requests"])
def create_request(request: Request, who: CurrentActor, payload: RequestInput, key: Key):
    return command(request, who, key, payload,
                   lambda flow: request_view(flow, flow.create_request(**payload.model_dump())), 201)


@router.get("/requests", response_model=Page[StaffRequestView | RequestView], tags=["requests"])
def list_requests(request: Request, who: CurrentActor, cursor: UUID | None = None, limit: Limit = 20):
    return query(request, who, lambda flow: page([request_view(flow, item) for item in flow.requests()], cursor, limit))


@router.get("/requests/{request_id}", response_model=StaffRequestView | RequestView, tags=["requests"])
def get_request(request_id: UUID, request: Request, who: CurrentActor):
    return query(request, who, lambda flow: request_view(flow, flow.request(request_id)))


@router.post("/requests/{request_id}/verification", response_model=StaffRequestView, tags=["requests"])
def verify(request_id: UUID, request: Request, who: CurrentActor, payload: Verification, key: Key):
    return command(request, who, key, payload, lambda flow: request_view(flow, flow.verify(request_id, payload.decision)))


@router.post("/requests/{request_id}/cancel", response_model=StaffRequestView | RequestView, tags=["requests"])
def cancel(request_id: UUID, request: Request, who: CurrentActor, key: Key):
    return command(request, who, key, None, lambda flow: request_view(flow, flow.cancel(request_id)))


@router.get("/inventory", response_model=Page[UnitView], tags=["inventory"])
def inventory(request: Request, who: CurrentActor, cursor: UUID | None = None, limit: Limit = 20):
    return query(request, who, lambda flow: page([UnitView.model_validate(unit) for unit in flow.stock()], cursor, limit))


@router.post("/requests/{request_id}/inventory-check", response_model=StaffRequestView, tags=["inventory"])
def inventory_check(request_id: UUID, request: Request, who: CurrentActor, payload: InventoryCheck, key: Key):
    return command(request, who, key, payload, lambda flow: request_view(flow,
        flow.inventory_check(request_id, **payload.model_dump())))


@router.get("/me/donor-profile", response_model=ProfileView, tags=["donors"])
def get_profile(request: Request, who: CurrentActor):
    return query(request, who, lambda flow: ProfileView.model_validate(flow.donor()))


@router.put("/me/donor-profile", response_model=ProfileView, tags=["donors"])
def save_profile(request: Request, who: CurrentActor, payload: ProfileInput):
    return query(request, who, lambda flow: ProfileView.model_validate(
        flow.save_donor(DonorProfile(id=who.id, **payload.model_dump()))))


@router.put("/me/availability", response_model=ProfileView, tags=["donors"])
def availability(request: Request, who: CurrentActor, payload: AvailabilityInput):
    return query(request, who, lambda flow: ProfileView.model_validate(
        flow.save_donor(replace(flow.donor(), available=payload.available))))


@router.put("/me/outreach-consent", response_model=ProfileView, tags=["donors"])
def consent(request: Request, who: CurrentActor, payload: ConsentInput):
    return query(request, who, lambda flow: ProfileView.model_validate(
        flow.save_donor(replace(flow.donor(), consent=payload.opted_in))))


@router.put("/me/preliminary-eligibility", response_model=ProfileView, tags=["donors"])
def preliminary(request: Request, who: CurrentActor, payload: ScreeningInput):
    return query(request, who, lambda flow: ProfileView.model_validate(
        flow.save_donor(replace(flow.donor(), ready_for_screening=payload.ready_for_screening))))


@router.get("/requests/{request_id}/candidates", response_model=list[CandidateView], tags=["coordination"])
def candidates(request_id: UUID, request: Request, who: CurrentActor):
    def list_candidates(flow: Workflow):
        item = flow.staff_request(request_id)
        return [CandidateView(id=donor.id, name=donor.name, location=donor.location,
            blood_group_label=donor.blood_group_label, exact_group=donor.blood_group_label == item.blood_group_label)
            for donor in flow.candidates(item)[:20]]
    return query(request, who, list_candidates)


@router.post("/requests/{request_id}/plans", response_model=PlanView, status_code=201, tags=["coordination"])
def create_plan(request_id: UUID, request: Request, who: CurrentActor, key: Key):
    return command(request, who, key, None, lambda flow: plan_view(flow, flow.create_plan(request_id)), 201)


@router.post("/plans/{plan_id}/decision", response_model=PlanView, tags=["coordination"])
def plan_decision(plan_id: UUID, request: Request, who: CurrentActor, payload: PlanDecision, key: Key):
    return command(request, who, key, payload, lambda flow: plan_view(flow, flow.plan_decision(plan_id, payload.decision)))


@router.post("/plans/{plan_id}/dispatch", response_model=StaffInvitationView, status_code=201, tags=["coordination"])
def dispatch(plan_id: UUID, request: Request, who: CurrentActor, key: Key):
    return command(request, who, key, None, lambda flow: staff_invitation(flow, flow.dispatch(plan_id)), 201)


@router.get("/me/notifications", response_model=Page[NotificationView], tags=["coordination"])
@router.get("/me/invitations", response_model=Page[NotificationView], tags=["coordination"])
def invitations(request: Request, who: CurrentActor, cursor: UUID | None = None, limit: Limit = 20):
    def list_invitations(flow: Workflow):
        flow.role(Role.DONOR)
        return page([notification(flow, item) for item in flow.repos.invitations.find(
            lambda item: item.donor_id == who.id)], cursor, limit)
    return query(request, who, list_invitations)


@router.post("/invitations/{invitation_id}/response", response_model=NotificationView, tags=["coordination"])
def respond(invitation_id: UUID, request: Request, who: CurrentActor, payload: InvitationDecision, key: Key):
    return command(request, who, key, payload, lambda flow: notification(flow, flow.respond(invitation_id, payload.decision)))


@router.post("/invitations/{invitation_id}/close", response_model=StaffInvitationView, tags=["coordination"])
def close(invitation_id: UUID, request: Request, who: CurrentActor, key: Key):
    return command(request, who, key, None, lambda flow: staff_invitation(flow, flow.close_invitation(invitation_id)))


@router.post("/invitations/{invitation_id}/appointment", response_model=StaffInvitationView, tags=["coordination"])
def appointment(invitation_id: UUID, request: Request, who: CurrentActor, payload: AppointmentInput, key: Key):
    return command(request, who, key, payload, lambda flow: staff_invitation(flow,
        flow.schedule(invitation_id, payload.appointment.astimezone(UTC))))


@router.post("/invitations/{invitation_id}/eligibility", response_model=StaffInvitationView, tags=["coordination"])
def eligibility(invitation_id: UUID, request: Request, who: CurrentActor, payload: EligibilityInput, key: Key):
    return command(request, who, key, payload, lambda flow: staff_invitation(flow,
        flow.eligibility(invitation_id, payload.decision)))


@router.post("/requests/{request_id}/donations", response_model=CollectionView, status_code=201, tags=["impact"])
def collect(request_id: UUID, request: Request, who: CurrentActor, payload: DonationInput, key: Key):
    return command(request, who, key, payload, lambda flow: CollectionView.model_validate(
        flow.collect(request_id, **payload.model_dump())), 201)


@router.post("/requests/{request_id}/utilization", response_model=UseView, status_code=201, tags=["impact"])
def use(request_id: UUID, request: Request, who: CurrentActor, payload: UtilizationInput, key: Key):
    return command(request, who, key, payload, lambda flow: UseView.model_validate(flow.use(request_id, **payload.model_dump())), 201)


@router.get("/me/donations", response_model=Page[DonorHistoryView], tags=["impact"])
def history(request: Request, who: CurrentActor, cursor: UUID | None = None, limit: Limit = 20):
    def list_history(flow: Workflow):
        flow.role(Role.DONOR)
        return page([donation_history(flow, item) for item in flow.repos.donations.find(
            lambda item: item.donor_id == who.id)], cursor, limit)
    return query(request, who, list_history)


@router.get("/me/impact", response_model=Page[ImpactView], tags=["impact"])
def donor_impact(request: Request, who: CurrentActor, cursor: UUID | None = None, limit: Limit = 20):
    def list_impact(flow: Workflow):
        flow.role(Role.DONOR)
        return page(impacts(flow, who.id), cursor, limit)
    return query(request, who, list_impact)


@router.post("/requests/{request_id}/gratitude", response_model=GratitudeReceipt, status_code=201, tags=["impact"])
def gratitude(request_id: UUID, request: Request, who: CurrentActor, payload: GratitudeInput, key: Key):
    return command(request, who, key, payload, lambda flow: GratitudeReceipt(
        id=flow.gratitude(request_id, payload.template_id).id), 201)


@router.get("/audit-events", response_model=Page[AuditView], tags=["audit"])
def audit_events(request: Request, who: CurrentActor, cursor: UUID | None = None, limit: Limit = 20):
    def list_audit(flow: Workflow):
        flow.role(Role.ADMIN)
        return page([AuditView.model_validate(item) for item in flow.repos.audit.find(lambda item: True)], cursor, limit)
    return query(request, who, list_audit)
