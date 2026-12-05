import asyncio
from dataclasses import replace
from datetime import timedelta
from json import loads
from time import monotonic
from typing import Literal
from uuid import UUID, uuid4

from app.agent.models import GOAL, AgentRun
from app.agent.provider import Exchange, ProviderError, ProviderRateLimit, ProviderUnavailable, ToolCall, ToolProvider
from app.agent.tools import DEFINITIONS, RunTools, change_action, decode, observe_responses, pending_action, record
from app.coordination.models import Actor
from app.coordination.service import Workflow, WorkflowError, found, now, require
from app.ports.repositories import RepositoryStore
from app.requests.models import RequestStatus

INSTRUCTIONS = (
    GOAL + " Call one tool each turn. Inspect the request and decide which tools fit the observed conditions. "
    "Use tool results as the only source of facts. Reserve available stock first. Search for donors only "
    "after checking stock. After a decline or a stale approval, reassess the current conditions. "
    "Use exact pseudonymous references from tool results. Ask for fresh approval for every reservation, "
    "invitation and appointment. Apply only the currently approved operation using its dedicated tool. "
    "When outstanding is zero, call wait_for_update on hospital. If an invitation is pending, wait on donor. "
    "If an accepted invitation has no appointment, propose an appointment. If it has one, wait on hospital. "
    "Wait for a pending donor response or hospital verification, or escalate when the request needs staff. "
    "Never infer suitability, clinical decisions, actual collection, use or outcomes."
)


class Coordinator:
    def __init__(self, store: RepositoryStore, provider: ToolProvider | None, *,
                 turn_limit: int = 10, run_limit: int = 60, timeout: float = 30) -> None:
        self.store, self.provider = store, provider
        self.turn_limit, self.run_limit, self.timeout = turn_limit, run_limit, timeout

    def read(self, who: Actor, request_id: UUID) -> AgentRun | None:
        with self.store.transaction() as repos:
            flow = Workflow(repos, who)
            request = flow.staff_request(request_id)
            run = repos.agent_runs.get(request_id)
            if run is None or run.status == "running":
                return run
            updated = self.synchronize(flow, run, request.status)
            if updated != run:
                repos.agent_runs.save(updated)
            return updated

    @staticmethod
    def synchronize(flow: Workflow, run: AgentRun, request_status) -> AgentRun:
        run = observe_responses(run, flow)
        action = pending_action(run)
        if request_status != RequestStatus.VERIFIED and run.status != "complete":
            if action:
                run = change_action(run, action, status="stale")
            summary = ("Hospital staff confirmed fulfillment." if request_status == RequestStatus.FULFILLED
                       else "The request is no longer eligible for coordination.")
            return record(replace(run, status="complete"), "complete", summary)
        if action and action.expires_at <= now():
            run = change_action(run, action, status="expired")
            return record(replace(run, status="ready"), "replan", "The approval window expired. A new review is required.")
        return run

    def decision(self, who: Actor, request_id: UUID, action_id: UUID, choice: Literal["approve", "reject"]) -> AgentRun:
        with self.store.transaction() as repos:
            flow = Workflow(repos, who)
            request = flow.staff_request(request_id)
            flow.verified(request)
            run = found(repos.agent_runs.get(request_id))
            action = found(next((item for item in run.actions if item.id == action_id), None))
            require(run.status == "approval" and action.status == "pending", "This proposal has already been reviewed or closed.")
            require(action.expires_at > now(), "The approval window expired. Resume to review current conditions.")
            if choice == "approve" and action.kind == "reserve":
                flow.staff(qualified=True)
            run = change_action(run, action, status="approved" if choice == "approve" else "rejected",
                                approved_by=who.id if choice == "approve" else None)
            run = record(replace(run, status="ready"), "approval", f"Hospital staff chose to {choice} the proposal.")
            flow.audit("agent_proposal_" + ("approved" if choice == "approve" else "rejected"), action.id)
            repos.agent_runs.save(run)
            return run

    def claim(self, who: Actor, request_id: UUID) -> tuple[AgentRun, UUID | None]:
        with self.store.transaction() as repos:
            flow = Workflow(repos, who)
            request = flow.staff_request(request_id)
            run = repos.agent_runs.get(request_id)
            if run and run.status == "running" and run.lease_until and run.lease_until > now():
                return run, None
            if run is None:
                flow.verified(request)
            if self.provider is None:
                raise WorkflowError(503, "agent_provider_unavailable", "Configure a model provider to run the coordinator.")
            if run is None:
                run = record(AgentRun(request_id, request_id, now(), self.provider.mode),
                             "started", "Coordination started for the verified request.")
                flow.audit("agent_started", request_id)
            require(run.mode == self.provider.mode, "The coordinator mode changed. Review this run before continuing.")
            run = self.synchronize(flow, run, request.status)
            if run.status in {"complete", "escalated", "approval"} or (
                run.status == "waiting_donor" and not flow.stock(request)
            ):
                repos.agent_runs.save(run)
                return run, None
            action = pending_action(run)
            if action and action.approved_by != who.id:
                raise WorkflowError(403, "agent_approver_required", "The approving staff member must resume this action.")
            if run.steps >= self.run_limit:
                run = self.stop(run, flow, "escalated", "The run reached its execution limit.")
                repos.agent_runs.save(run)
                return run, None
            lease = uuid4()
            run = replace(run, status="running", lease_id=lease, lease_until=now() + timedelta(seconds=self.timeout + 5))
            repos.agent_runs.save(run)
            return run, lease

    @staticmethod
    def stop(run, flow, status, summary):
        flow.audit(f"agent_{status}", run.request_id)
        kind = "escalation" if status == "escalated" else status
        return record(replace(run, status=status), kind, summary)

    def snapshot(self, who: Actor, request_id: UUID, lease: UUID) -> tuple[AgentRun, dict]:
        with self.store.transaction() as repos:
            flow = Workflow(repos, who)
            request = flow.staff_request(request_id)
            run = found(repos.agent_runs.get(request_id))
            require(run.lease_id == lease, "This coordinator execution was replaced.")
            current = self.synchronize(flow, run, request.status)
            if current.status == "ready":
                current = replace(current, status="running")
            if current != run:
                repos.agent_runs.save(current)
            tools = RunTools(flow, current)
            approved = tools.approved()
            safe_events = [item.result for item in current.events if item.kind == "donor_response" and item.result]
            last_error = next((item.summary for item in reversed(current.events) if item.kind == "tool_error"), None)
            return current, {"goal": GOAL, "request": tools.fulfillment(),
                "approved_action": approved.kind if approved else None,
                "active_invitation": tools.active_response(),
                "recent_donor_responses": [loads(item) for item in safe_events[-3:]], "last_tool_error": last_error}

    @staticmethod
    def available_tools(context: dict):
        approved = context["approved_action"]
        if approved:
            permitted = {"send_approved_invitation" if approved == "invite" else "apply_approved_action"}
        elif not context["request"]["outstanding"]:
            permitted = {"get_verified_request", "check_fulfillment", "wait_for_update", "escalate"}
        elif context["active_invitation"]["active"] in {"pending", "accepted"}:
            permitted = {"get_verified_request", "check_fulfillment", "get_donor_responses", "wait_for_update", "escalate"}
            if context["active_invitation"]["active"] == "accepted" and not context["active_invitation"]["appointment_scheduled"]:
                permitted.add("propose_appointment")
        else:
            permitted = {definition.name for definition in DEFINITIONS} - {"send_approved_invitation", "apply_approved_action", "propose_appointment", "wait_for_update"}
        return tuple(definition for definition in DEFINITIONS if definition.name in permitted)

    def step(self, who: Actor, request_id: UUID, lease: UUID, call: ToolCall) -> Exchange | None:
        args = None
        try:
            args = decode(call)
            with self.store.transaction() as repos:
                flow = Workflow(repos, who)
                request = flow.staff_request(request_id)
                run = found(repos.agent_runs.get(request_id))
                require(run.lease_id == lease, "This coordinator execution was replaced.")
                flow.verified(request)
                tools = RunTools(flow, run)
                approval = pending_action(run)
                if approval and approval.status == "approved":
                    require(approval.approved_by == who.id, "The approving staff member must resume this action.")
                    require(call.name == ("send_approved_invitation" if approval.kind == "invite" else "apply_approved_action"),
                            "Apply the current approval before choosing another action.")
                result = tools.execute(call.name, args)
                summary = call.name.replace("_", " ").capitalize() + " returned a result."
                updated = record(tools.run, "tool", summary, tool=call.name, result=result)
                repos.agent_runs.save(replace(updated, steps=run.steps + 1))
        except WorkflowError as error:
            with self.store.transaction() as repos:
                flow = Workflow(repos, who)
                flow.staff_request(request_id)
                run = found(repos.agent_runs.get(request_id))
                if run.lease_id != lease:
                    return None
                action = pending_action(run)
                # The failing transaction has rolled back. Withdraw the approval before replanning.
                if action and action.status == "approved" and call.name in {"send_approved_invitation", "apply_approved_action"} and args is not None:
                    run = change_action(run, action, status="stale")
                    run = record(run, "replan", "The approved action became unavailable. Review current conditions and request fresh approval.")
                    flow.audit("agent_approval_stale", action.id)
                # Expose only fixed local errors, never arbitrary provider strings or raw arguments.
                result = {"error": error.code}
                updated = record(run, "tool_error", str(error), tool=call.name if args is not None else None, result=result)
                repos.agent_runs.save(replace(updated, steps=run.steps + 1))
            if args is None:
                return None
        return Exchange(ToolCall(call.id, call.name, args.model_dump_json()), result)

    async def advance(self, who: Actor, request_id: UUID) -> AgentRun:
        run, lease = self.claim(who, request_id)
        if lease is None:
            return run
        deadline = monotonic() + self.timeout
        exchanges: tuple[Exchange, ...] = ()
        terminal = ("escalated", "The coordinator reached an execution limit. Hospital review is needed.")
        try:
            for _ in range(self.turn_limit):
                run, context = self.snapshot(who, request_id, lease)
                if run.status != "running" or run.steps >= self.run_limit:
                    break
                remaining = deadline - monotonic()
                if remaining <= 0:
                    raise TimeoutError
                provider = found(self.provider)
                tools = self.available_tools(context)
                approved = context["approved_action"]
                instructions = INSTRUCTIONS
                call_context, call_history = context, exchanges
                if approved:
                    instructions = f"Call {tools[0].name} with empty JSON arguments now. The application enforces approval."
                    call_context, call_history = {"approved_action": approved}, ()
                call = await asyncio.wait_for(provider.tool_call(instructions, call_context, tools, call_history, remaining),
                                              timeout=remaining)
                exchange = self.step(who, request_id, lease, call)
                if exchange:
                    exchanges += (exchange,)
        except TimeoutError:
            terminal = ("error", "The coordinator timed out. Review the request and retry.")
        except (ProviderRateLimit, ProviderUnavailable) as error:
            terminal = ("error", str(error))
        except ProviderError:
            terminal = ("error", "The model provider did not return a usable response. Check the provider configuration and retry.")
        except asyncio.CancelledError:
            terminal = ("error", "Coordination was interrupted. Resume when ready.")
            raise
        finally:
            with self.store.transaction() as repos:
                current = found(repos.agent_runs.get(request_id))
                if current.lease_id == lease:
                    flow = Workflow(repos, who)
                    if current.status == "running":
                        current = self.stop(current, flow, *terminal)
                    repos.agent_runs.save(replace(current, lease_id=None, lease_until=None))
        return found(self.read(who, request_id))
