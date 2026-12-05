from dataclasses import replace
from datetime import UTC, datetime, time, timedelta
from json import dumps, loads
from typing import Annotated, Literal
from uuid import UUID, uuid4, uuid5
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.agent.models import AgentAction, AgentEvent, AgentRun
from app.agent.provider import ToolCall, ToolDefinition
from app.coordination.models import InvitationStatus
from app.coordination.service import Workflow, WorkflowError, found, now, require
from app.inventory.models import UnitState
from app.requests.models import BloodRequest, InventoryOutcome, RequestStatus


class Args(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Reserve(Args):
    units: Annotated[list[UUID], Field(min_length=1, max_length=20)]


class Invite(Args):
    candidate: UUID


class Appointment(Args):
    slot: Literal["morning", "afternoon"]


class Wait(Args):
    on: Literal["donor", "hospital"]


class Escalate(Args):
    reason: Literal["no_candidates", "staff_review", "conditions_changed"]


TOOLS = {
    "get_verified_request": (Args, "Get scope-limited request status and allocation counts."),
    "check_fulfillment": (Args, "Check allocated, utilized and outstanding quantities."),
    "check_inventory": (Args, "List pseudonymous, screened unit references for the current request."),
    "propose_reservation": (Reserve, "Propose exact stock unit references returned by check_inventory, then wait for staff approval."),
    "search_donors": (Args, "List ranked pseudonymous candidates once suitable stock is absent."),
    "request_outreach_approval": (Invite, "Propose an invitation for an exact reference from search_donors."),
    "send_approved_invitation": (Args, "Send only the invitation bound to the current approved action."),
    "get_donor_responses": (Args, "Check local invitation status, decline count and appointment state."),
    "propose_appointment": (Appointment, "Ask staff to approve a backend-selected time slot for the active accepted invitation."),
    "apply_approved_action": (Args, "Apply the current approved reservation or appointment exactly as reviewed."),
    "wait_for_update": (Wait, "Pause while an invitation is pending or staff need to verify collection or use."),
    "escalate": (Escalate, "Flag the unresolved request for hospital review and stop."),
}

DEFINITIONS = tuple(ToolDefinition(name, description, arguments.model_json_schema())
                    for name, (arguments, description) in TOOLS.items())
OUTREACH_LIMIT = 3
APPROVAL_MINUTES = 10


def decode(call: ToolCall) -> Args:
    definition = TOOLS.get(call.name)
    if definition is None:
        raise WorkflowError(422, "invalid_agent_tool", "The coordinator selected an unsupported tool.")
    try:
        return definition[0].model_validate_json(call.arguments)
    except ValidationError as exc:
        raise WorkflowError(422, "invalid_agent_arguments", "The selected tool received invalid arguments.") from exc


def record(run: AgentRun, kind: str, summary: str, *, tool: str | None = None, result: dict | None = None) -> AgentRun:
    event = AgentEvent(uuid4(), kind, summary, now(), tool, dumps(result, sort_keys=True) if result is not None else None)
    return replace(run, events=(*run.events, event))


def pending_action(run: AgentRun) -> AgentAction | None:
    return next((action for action in reversed(run.actions) if action.status in {"pending", "approved"}), None)


def change_action(run: AgentRun, action: AgentAction, **changes) -> AgentRun:
    return replace(run, actions=tuple(replace(item, **changes) if item.id == action.id else item for item in run.actions))


def cohort(flow: Workflow, request: BloodRequest):
    return flow.repos.invitations.find(lambda item: item.request_id == request.id)


def observe_responses(run: AgentRun, flow: Workflow) -> AgentRun:
    request = flow.staff_request(run.request_id)
    invitations = cohort(flow, request)
    before = dict(run.observed)
    for invitation in invitations:
        status = invitation.status.value
        if before.get(invitation.id) != status and status in {"accepted", "declined", "closed"}:
            run = record(run, "donor_response", f"An invitation was {status}.",
                         result={"response": status})
            run = record(run, "replan", "The invitation changed. Review the updated request before choosing the next action.")
            if run.status in {"waiting_donor", "waiting_hospital"}:
                run = replace(run, status="ready")
    return replace(run, observed=tuple((item.id, item.status.value) for item in invitations))


class RunTools:
    def __init__(self, flow: Workflow, run: AgentRun) -> None:
        self.flow = flow
        self.run = run
        self.request = flow.staff_request(run.request_id)

    def alias(self, identifier: UUID) -> UUID:
        return uuid5(self.run.id, str(identifier))

    def fulfillment(self) -> dict:
        units = self.flow.allocations(self.request)
        return {
            "status": self.request.status.value, "required": self.request.quantity, "allocated": len(units),
            "utilized": sum(unit.state == UnitState.USED for unit in units),
            "outstanding": self.request.quantity - len(units),
        }

    def approved(self) -> AgentAction | None:
        action = pending_action(self.run)
        return action if action and action.status == "approved" else None

    def active(self):
        return next(iter(self.flow.active_invitations(self.request)), None)

    def active_response(self) -> dict:
        active = self.active()
        return {"active": active.status.value if active else None,
                "appointment_scheduled": bool(active and active.appointment)}

    def inventory(self):
        return sorted(self.flow.stock(self.request), key=lambda item: (
            item.blood_group_label != self.request.blood_group_label, item.id))

    def donors(self):
        if not self.fulfillment()["outstanding"] or self.inventory() or self.active() or len(cohort(self.flow, self.request)) >= OUTREACH_LIMIT:
            return []
        rejected = {loads(item.arguments)["donor_id"] for item in self.run.actions
                    if item.kind == "invite" and item.status == "rejected"}
        return [donor for donor in self.flow.rank_candidates(self.request) if str(donor.id) not in rejected][:12]

    def propose(self, kind, arguments: dict, summary: str) -> dict:
        require(pending_action(self.run) is None, "An action is already awaiting review.")
        encoded = dumps(arguments, sort_keys=True)
        require(not any(item.kind == kind and item.arguments == encoded and item.status in {"rejected", "consumed"}
                        for item in self.run.actions), "This exact action was already reviewed.")
        action = AgentAction(uuid4(), kind, encoded, summary, now() + timedelta(minutes=APPROVAL_MINUTES))
        self.run = replace(self.run, actions=(*self.run.actions, action), status="approval")
        self.run = record(self.run, "proposal", summary)
        return {"approval_required": True, "action": kind, "expires_in_minutes": APPROVAL_MINUTES}

    def reserve(self, args: Reserve) -> dict:
        stock = {self.alias(unit.id): unit for unit in self.reviewable_stock()}
        require(len(set(args.units)) == len(args.units) and all(ref in stock for ref in args.units)
                and len(args.units) <= self.fulfillment()["outstanding"], "Choose distinct available unit references within the outstanding quantity.")
        units = [stock[ref] for ref in args.units]
        identifiers = sorted(str(unit.id) for unit in units)
        codes = ", ".join(unit.trace_code for unit in units)
        return self.propose("reserve", {"units": identifiers}, f"Confirm suitability and reserve {len(units)} unit(s): {codes}.")

    def reviewable_stock(self):
        rejected = {identifier for item in self.run.actions if item.kind == "reserve" and item.status == "rejected"
                    for identifier in loads(item.arguments)["units"]}
        return [unit for unit in self.inventory() if str(unit.id) not in rejected]

    def invite(self, args: Invite) -> dict:
        donor = next((item for item in self.donors() if self.alias(item.id) == args.candidate), None)
        require(donor is not None and self.fulfillment()["outstanding"] > 0, "Choose a current candidate after checking inventory.")
        donor = found(donor)
        return self.propose("invite", {"donor_id": str(donor.id), "channel": "in_app", "template_version": "invitation.v1"},
                            f"Send the in app invitation to {donor.name}.")

    def appointment(self, args: Appointment) -> dict:
        invitation = self.active()
        require(invitation is not None and invitation.status == InvitationStatus.ACCEPTED
                and invitation.appointment is None, "An accepted invitation without an appointment is required.")
        invitation = found(invitation)
        zone = UTC
        try:
            zone = ZoneInfo("Asia/Karachi")
        except ZoneInfoNotFoundError:
            from datetime import timezone
            zone = timezone(timedelta(hours=5))
        tomorrow = now().astimezone(zone).date() + timedelta(days=1)
        slot = datetime.combine(tomorrow, time(10 if args.slot == "morning" else 14), zone)
        return self.propose("appointment", {"invitation_id": str(invitation.id), "time": slot.isoformat()},
                            f"Schedule the accepted invitation for {slot:%d %b %Y, %H:%M} PKT.")

    def apply(self, *, invite: bool) -> dict:
        action = self.approved()
        require(action is not None and action.expires_at > now(), "This tool needs a current hospital approval.")
        action = found(action)
        require(action.approved_by is not None and (action.kind == "invite") == invite, "The approval does not cover this operation.")
        arguments = loads(action.arguments)
        flow, request = self.flow, self.request
        if action.kind == "invite":
            require(len(cohort(flow, request)) < OUTREACH_LIMIT, "The outreach limit for this request was reached.")
            require(arguments["channel"] == "in_app" and arguments["template_version"] == "invitation.v1",
                    "The invitation no longer matches the approved template.")
            if request.inventory_outcome != InventoryOutcome.UNAVAILABLE:
                flow.inventory_check(request.id, "unavailable", None, False)
            plan = flow.create_plan(request.id, UUID(arguments["donor_id"]))
            flow.plan_decision(plan.id, "approve")
            flow.dispatch(plan.id)
        elif action.kind == "reserve":
            flow.staff(qualified=True)
            for identifier in arguments["units"]:
                flow.inventory_check(request.id, "reserve", UUID(identifier), True)
        else:
            invitation_id = UUID(arguments["invitation_id"])
            invitation = flow.invitation(invitation_id)
            require(invitation.request_id == request.id and invitation.appointment is None,
                    "The invitation already has an appointment or no longer belongs to this request.")
            flow.schedule(invitation_id, datetime.fromisoformat(arguments["time"]).astimezone(UTC))
        flow.audit("agent_action_completed", action.id)
        self.run = change_action(self.run, action, status="consumed")
        self.run = record(self.run, "completed_action", action.summary)
        if action.kind == "invite":
            self.run = replace(self.run, status="waiting_donor")
        elif action.kind == "appointment" or len(flow.allocations(request)) == request.quantity:
            self.run = replace(self.run, status="waiting_hospital")
        return {"completed": action.kind}

    def execute(self, name: str, args: Args) -> dict:
        if name in {"get_verified_request", "check_fulfillment"}:
            return self.fulfillment()
        if name == "check_inventory":
            count = self.fulfillment()["outstanding"]
            return {"available": len(self.inventory()),
                    "options": [str(self.alias(unit.id)) for unit in self.reviewable_stock()[:max(0, count)]]}
        if name == "search_donors":
            return {"candidates": [{"ref": str(self.alias(item.id)),
                "exact_group": item.blood_group_label == self.request.blood_group_label} for item in self.donors()]}
        if name == "get_donor_responses":
            return {**self.active_response(),
                    "declined": sum(item.status == InvitationStatus.DECLINED for item in cohort(self.flow, self.request))}
        if isinstance(args, Reserve):
            return self.reserve(args)
        if isinstance(args, Invite):
            return self.invite(args)
        if isinstance(args, Appointment):
            return self.appointment(args)
        if name in {"apply_approved_action", "send_approved_invitation"}:
            return self.apply(invite=name == "send_approved_invitation")
        if isinstance(args, Wait):
            active = self.active()
            if args.on == "donor":
                require(active is not None and active.status == InvitationStatus.PENDING,
                        "No donor response is currently pending.")
            else:
                require(self.fulfillment()["outstanding"] == 0 or bool(active and active.appointment),
                        "A staff verification or scheduled appointment must be pending.")
            self.run = replace(self.run, status=f"waiting_{args.on}")
            return {"waiting_for": args.on}
        if isinstance(args, Escalate):
            self.run = record(replace(self.run, status="escalated"), "escalation", "Hospital review requested.",
                              result={"reason": args.reason})
            self.flow.audit("agent_escalated", self.request.id)
            return {"escalated": True}
        raise WorkflowError(422, "invalid_agent_tool", "The selected tool is unavailable.")
