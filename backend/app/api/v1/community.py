from datetime import datetime, timedelta, timezone
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Request
from pydantic import BaseModel

from app.api.v1.dependencies import CurrentActor, Key, Limit, command, page, query
from app.api.v1.schemas import Input, Page
from app.api.v1.views import hospital_name
from app.coordination.gratitude import GRATITUDE, Gratitude
from app.coordination.models import Donation, Role
from app.coordination.service import Workflow, found
from app.requests.models import RequestStatus

router = APIRouter(tags=["community"])


class Milestone(BaseModel):
    kind: Literal["accepted", "appointment", "collection", "allocation", "utilization"]
    at: datetime
    appointment_at: datetime | None = None


class Certificate(BaseModel):
    reference: str
    donor_name: str
    donation_date: str
    verification_status: Literal["Collection verified"] = "Collection verified"
    fictional_demo: bool


class Journey(BaseModel):
    id: UUID
    hospital_name: str
    milestones: list[Milestone]
    certificate: Certificate | None = None


class CommunityImpact(BaseModel):
    registered_donors: int
    verified_donations: int
    fulfilled_requests: int
    verified_utilizations: int
    fictional_demo: bool


class ModerationInput(Input):
    decision: Literal["approve", "reject"]


class ModerationView(BaseModel):
    id: UUID
    message: str
    submitted_at: datetime
    status: Literal["pending", "approved", "rejected"]


def moderation_view(message: Gratitude) -> ModerationView:
    return ModerationView(id=message.id, message=GRATITUDE[message.template_id],
                          submitted_at=message.submitted_at, status=message.status)


def certificate(donation: Donation, fictional_demo: bool) -> Certificate | None:
    if donation.donor_name is None:
        return None
    return Certificate(reference=f"RIPPLE-{donation.id.hex.upper()}", donor_name=donation.donor_name,
        donation_date=donation.verified_at.astimezone(timezone(timedelta(hours=5))).date().isoformat(), fictional_demo=fictional_demo)


@router.get("/me/journeys", response_model=Page[Journey])
def journeys(request: Request, who: CurrentActor, cursor: UUID | None = None, limit: Limit = 20):
    def read(flow: Workflow):
        flow.role(Role.DONOR)
        donations = {item.invitation_id: item for item in flow.repos.donations.find(lambda item: item.donor_id == who.id)}
        result = []
        for invitation in flow.repos.invitations.find(lambda item: item.donor_id == who.id and item.accepted_at is not None):
            milestones = [Milestone(kind="accepted", at=found(invitation.accepted_at))]
            if invitation.appointment_scheduled_at and invitation.appointment:
                milestones.append(Milestone(kind="appointment", at=invitation.appointment_scheduled_at, appointment_at=invitation.appointment))
            donation = donations.get(invitation.id)
            if donation:
                milestones.append(Milestone(kind="collection", at=donation.verified_at))
                unit = flow.repos.inventory.get(donation.unit_id)
                if unit and unit.donation_id == donation.id and unit.reservation_request_id == donation.request_id:
                    # Allocation and collection are recorded in the same transaction.
                    milestones.append(Milestone(kind="allocation", at=donation.verified_at))
                uses = flow.repos.utilizations.find(lambda use: use.unit_id == donation.unit_id and use.request_id == donation.request_id)
                milestones.extend(Milestone(kind="utilization", at=use.verified_at) for use in uses)
            result.append(Journey(id=invitation.id, hospital_name=hospital_name(flow, found(flow.repos.requests.get(invitation.request_id))),
                                  milestones=milestones,
                                  certificate=certificate(donation, request.app.state.fictional_records) if donation else None))
        return page(result, cursor, limit)
    return query(request, who, read)


@router.get("/community/impact", response_model=CommunityImpact)
def community_impact(request: Request, who: CurrentActor):
    def read(flow: Workflow):
        return CommunityImpact(
            registered_donors=len(flow.repos.donors.find(lambda _: True)),
            verified_donations=len(flow.repos.donations.find(lambda _: True)),
            fulfilled_requests=len(flow.repos.requests.find(lambda item: item.status == RequestStatus.FULFILLED)),
            verified_utilizations=len(flow.repos.utilizations.find(lambda _: True)),
            fictional_demo=request.app.state.fictional_records,
        )
    return query(request, who, read)


@router.get("/gratitude/pending", response_model=Page[ModerationView])
def pending_gratitude(request: Request, who: CurrentActor, cursor: UUID | None = None, limit: Limit = 20):
    def read(flow: Workflow):
        hospital = flow.staff()
        request_ids = {item.id for item in flow.repos.requests.find(lambda item: item.hospital_id == hospital)}
        utilization_ids = {item.id for item in flow.repos.utilizations.find(lambda item: item.request_id in request_ids)}
        rows = flow.repos.gratitude.find(lambda item: item.status == "pending" and item.id in utilization_ids)
        return page([moderation_view(item) for item in rows], cursor, limit)
    return query(request, who, read)


@router.post("/gratitude/{id}/moderation", response_model=ModerationView)
def moderate_gratitude(id: UUID, request: Request, who: CurrentActor, key: Key, payload: ModerationInput):
    return command(request, who, key, payload, lambda flow: moderation_view(flow.moderate_gratitude(id, payload.decision)))
