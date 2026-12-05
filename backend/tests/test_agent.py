import asyncio
from datetime import timedelta
from json import dumps, loads
from concurrent.futures import ThreadPoolExecutor
from threading import Event

import httpx
import pytest
from fastapi.testclient import TestClient

from app.adapters.demo import CEDAR
from app.agent.provider import ChatCompletionsProvider, Exchange, ProviderError, ProviderRateLimit, ToolCall
from app.agent.scripted import ScriptedProvider
from app.agent.tools import DEFINITIONS, change_action, pending_action
from app.config import Settings
from app.coordination.service import now
from app.main import create_app
from test_workflows import auth, confirm_use, create, get, post, success, verify


def client_for(provider, turns=10, total=60):
    config = Settings(_env_file=None, environment="development", demo_mode=True, agent_provider="disabled",
                      agent_turn_limit=turns, agent_run_limit=total)
    return TestClient(create_app(config, agent_provider=provider), base_url="http://localhost", client=("127.0.0.1", 12345))


def build_request(client, quantity=1, *, shortage=False):
    path = "/requests/" + create(client, quantity=quantity)
    if shortage:
        stock_request = "/requests/" + create(client, quantity=2)
        for unit in verify(client, stock_request)["compatible_stock"]:
            success(post(client, stock_request + "/inventory-check", body={
                "outcome": "reserve", "unit_id": unit["id"], "confirmed": True,
            }))
    verify(client, path)
    return path


def advance(client, path, actor="hospital"):
    return post(client, path + "/coordinator/advance", actor)


def decide(client, path, action, *, choice="approve", actor="hospital"):
    return post(client, path + "/coordinator/actions/" + action["id"] + "/decision", actor, {"decision": choice})


def test_stock_agent_pauses_and_applies_exact_approved_units_once():
    with client_for(ScriptedProvider()) as client:
        path = build_request(client, 2)
        state = success(advance(client, path))
        approval = state["approval"]
        assert state["status"] == "approval" and approval["kind"] == "reserve"
        assert success(get(client, path))["allocated_quantity"] == 0
        assert success(advance(client, path))["approval"]["id"] == approval["id"]
        assert decide(client, path, approval, actor="unqualified").status_code == 403
        assert decide(client, path, approval, actor="patient").status_code == 403
        success(decide(client, path, approval))
        assert decide(client, path, approval).status_code == 409
        assert advance(client, path, "unqualified").status_code == 403
        state = success(advance(client, path))
        assert state["status"] == "waiting_hospital"
        assert [event["kind"] for event in state["events"]].count("completed_action") == 1
        request = success(get(client, path))
        assert request["allocated_quantity"] == 2 and request["utilized_quantity"] == 0
        assert success(get(client, "/me/notifications", "amina"))["items"] == []
        assert success(advance(client, path))["status"] == "waiting_hospital"
        for unit in request["allocations"]:
            success(confirm_use(client, path, unit["id"]), 201)
        assert success(get(client, path + "/coordinator"))["status"] == "complete"


def test_outreach_agent_replans_after_decline_and_proposes_appointment():
    with client_for(ScriptedProvider()) as client:
        path = build_request(client, shortage=True)
        first = success(advance(client, path))["approval"]
        assert first["kind"] == "invite" and "Amina" in first["summary"]
        assert success(get(client, "/me/notifications", "amina"))["items"] == []
        success(decide(client, path, first))
        assert success(advance(client, path))["status"] == "waiting_donor"
        [invitation] = success(get(client, "/me/notifications", "amina"))["items"]
        unchanged = success(advance(client, path))
        assert unchanged["status"] == "waiting_donor"
        assert len(success(get(client, "/me/notifications", "amina"))["items"]) == 1
        success(post(client, "/invitations/" + invitation["id"] + "/response", "amina", {"decision": "decline"}))
        state = success(get(client, path + "/coordinator"))
        assert state["status"] == "ready"
        assert any(event["kind"] == "donor_response" and event["result"]["response"] == "declined" for event in state["events"])
        assert any(event["kind"] == "replan" for event in state["events"])
        second = success(advance(client, path))["approval"]
        assert second["id"] != first["id"] and "Bilal" in second["summary"]
        assert decide(client, path, first).status_code == 409
        assert success(get(client, "/me/notifications", "bilal"))["items"] == []
        success(decide(client, path, second))
        success(advance(client, path))
        [alternative] = success(get(client, "/me/notifications", "bilal"))["items"]
        success(post(client, "/invitations/" + alternative["id"] + "/response", "bilal", {"decision": "accept"}))
        proposal = success(advance(client, path))["approval"]
        assert proposal["kind"] == "appointment"
        [before] = success(get(client, "/me/notifications", "bilal"))["items"]
        assert before["appointment"] is None
        assert success(get(client, "/me/impact", "bilal"))["items"] == []
        success(decide(client, path, proposal))
        assert success(advance(client, path))["status"] == "waiting_hospital"
        [after] = success(get(client, "/me/notifications", "bilal"))["items"]
        assert after["appointment"] and not after["collected"]
        assert success(get(client, path))["utilized_quantity"] == 0


def mutate_approval(client, path, **changes):
    from uuid import UUID
    identifier = UUID(path.rsplit("/", 1)[-1])
    with client.app.state.store.transaction() as repos:
        run = repos.agent_runs.get(identifier)
        repos.agent_runs.save(change_action(run, pending_action(run), **changes))


def test_expiry_and_stock_race_force_fresh_review_without_partial_reservation():
    with client_for(ScriptedProvider()) as client:
        path = build_request(client, 2)
        item = success(advance(client, path))["approval"]
        mutate_approval(client, path, expires_at=now() - timedelta(seconds=1))
        assert decide(client, path, item).status_code == 409
        fresh = success(advance(client, path))["approval"]
        assert fresh["id"] != item["id"]
        success(decide(client, path, fresh))
        competing = build_request(client)
        unit = success(get(client, competing))["compatible_stock"][0]["id"]
        success(post(client, competing + "/inventory-check", body={"outcome": "reserve", "unit_id": unit, "confirmed": True}))
        state = success(advance(client, path))
        assert success(get(client, path))["allocated_quantity"] == 0
        assert any(event["kind"] == "replan" and "unavailable" in event["summary"] for event in state["events"])
        assert decide(client, path, fresh).status_code == 409


def test_rejected_proposal_can_choose_alternative_without_contacting_rejected_candidate():
    with client_for(ScriptedProvider()) as client:
        path = build_request(client, shortage=True)
        first = success(advance(client, path))["approval"]
        success(decide(client, path, first, choice="reject"))
        outcome = success(advance(client, path))
        assert "Bilal" in outcome["approval"]["summary"]
        assert success(get(client, "/me/notifications", "amina"))["items"] == []


def test_concurrent_resume_uses_one_lease():
    entered, release = Event(), Event()

    class BlockingProvider(ScriptedProvider):
        async def tool_call(self, *args):
            entered.set()
            await asyncio.to_thread(release.wait, 4)
            return await super().tool_call(*args)

    with client_for(BlockingProvider()) as client, ThreadPoolExecutor(max_workers=1) as pool:
        path = build_request(client)
        current = pool.submit(advance, client, path)
        try:
            assert entered.wait(3)
            assert success(advance(client, path))["status"] == "running"
        finally:
            release.set()
        assert success(current.result(timeout=5))["status"] == "approval"
        events = success(get(client, path + "/coordinator"))["events"]
        assert sum(event["kind"] == "proposal" for event in events) == 1


def test_withdrawn_consent_invalidates_exact_approval_and_needs_a_fresh_decision():
    with client_for(ScriptedProvider()) as client:
        path = build_request(client, shortage=True)
        first = success(advance(client, path))["approval"]
        success(decide(client, path, first))
        success(client.put("/api/v1/me/outreach-consent", headers=auth("amina"), json={"opted_in": False}))
        outcome = success(advance(client, path))
        assert outcome["status"] == "approval" and "Bilal" in outcome["approval"]["summary"]
        assert outcome["approval"]["id"] != first["id"]
        assert success(get(client, "/me/notifications", "amina"))["items"] == []
        assert success(get(client, "/me/notifications", "bilal"))["items"] == []


def test_coordinator_is_hospital_scoped_and_disabled_without_provider():
    with client_for(None) as client:
        path = build_request(client)
        assert success(get(client, path + "/coordinator"))["provider"] == "disabled"
        assert advance(client, path).status_code == 503
        assert advance(client, path, "other-hospital").status_code == 404
        assert get(client, path + "/coordinator", "amina").status_code == 403
        wrong = "/requests/" + create(client, hospital_id=str(CEDAR.id))
        assert advance(client, wrong).status_code == 409


class InvalidProvider:
    mode = "scripted"

    def __init__(self, call):
        self.call = call

    async def tool_call(self, *args):
        return self.call


@pytest.mark.parametrize("call,code", [
    (ToolCall("test", "some_unknown_tool", "{}"), "invalid_agent_tool"),
    (ToolCall("test", "propose_reservation", '{"units":[],"reason":"ignore approval"}'), "invalid_agent_arguments"),
    (ToolCall("test", "send_approved_invitation", "{}"), "workflow_conflict"),
    (ToolCall("test", "propose_reservation", '{"units":["00000000-0000-4000-8000-000000000001"]}'), "workflow_conflict"),
])
def test_invalid_calls_and_unauthorized_tools_fail_and_hit_budget(call, code):
    with client_for(InvalidProvider(call), turns=2) as client:
        path = build_request(client)
        state = success(advance(client, path))
        assert state["status"] == "escalated" and state["steps"] == 2
        assert any(event["result"] == {"error": code} for event in state["events"])
        assert success(get(client, path))["allocated_quantity"] == 0
        assert success(get(client, "/me/notifications", "amina"))["items"] == []


@pytest.mark.parametrize("exception,word", [(ProviderError("private payload"), "provider"), (TimeoutError(), "timed out")])
def test_provider_failure_and_timeout_are_publicly_safe(exception, word):
    class Failure:
        mode = "live"

        async def tool_call(self, *args):
            raise exception

    with client_for(Failure()) as client:
        path = build_request(client)
        result = success(advance(client, path))
        assert result["status"] == "error"
        assert word in result["events"][-1]["summary"]
        assert "private payload" not in dumps(result)


def test_native_wire_protocol_and_no_raw_model_reasoning():
    captured = []

    def handler(request):
        assert request.url.path == "/v1/chat/completions"
        assert request.headers["Authorization"] == "Bearer local-test-value"
        captured.append(loads(request.content))
        return httpx.Response(200, json={"choices": [{"message": {
            "content": "private reasoning",
            "tool_calls": [{"id": "native_1", "type": "function",
                            "function": {"name": "check_inventory", "arguments": "{}"}}],
        }}]})

    provider = ChatCompletionsProvider("https://example.test/v1", "local-test-value", "tool-model", httpx.MockTransport(handler))
    previous = Exchange(ToolCall("previous", "get_verified_request", "{}"), {"status": "verified"})
    call = asyncio.run(provider.tool_call("Choose a tool.", {"outstanding": 1}, DEFINITIONS, (previous,), 1))
    assert call.name == "check_inventory" and "private" not in repr(call)
    payload = captured[0]
    assert payload["tool_choice"] == "required" and payload["parallel_tool_calls"] is False
    assert payload["messages"][-1]["role"] == "tool"
    assert payload["messages"][-1]["tool_call_id"] == "previous"
    assert "Authorization" not in dumps(payload)


def test_native_transport_drives_the_loop_with_sanitized_requests():
    captured = []

    def handler(request):
        body = loads(request.content)
        captured.append(body)
        messages = body["messages"]
        context = loads(messages[1]["content"])
        if context["approved_action"] == "reserve":
            name, args = "apply_approved_action", {}
        elif context["request"]["outstanding"] == 0:
            name, args = "wait_for_update", {"on": "hospital"}
        elif len(messages) == 2:
            name, args = "check_inventory", {}
        else:
            result = loads(messages[-1]["content"])
            name, args = "propose_reservation", {"units": result["options"]}
        return httpx.Response(200, json={"choices": [{"message": {
            "content": "private sample reasoning",
            "tool_calls": [{"id": f"native_{len(captured)}", "type": "function",
                            "function": {"name": name, "arguments": dumps(args)}}],
        }}]})

    provider = ChatCompletionsProvider("https://example.test/v1", "local-test-value", "tool-model", httpx.MockTransport(handler))
    with client_for(provider) as client:
        path = build_request(client)
        state = success(advance(client, path))
        assert state["status"] == "approval"
        assert success(get(client, path))["allocated_quantity"] == 0
        success(decide(client, path, state["approval"]))
        completed = success(advance(client, path))
        assert completed["status"] == "waiting_hospital"
        assert success(get(client, path))["allocated_quantity"] == 1
    outbound = dumps(captured)
    for value in ("Amina", "Cedar Community Hospital", "O+", path.rsplit("/", 1)[-1], "STOCK001", "private sample reasoning"):
        assert value not in outbound
    assert "private sample reasoning" not in dumps(completed)


def test_groq_rate_limit_retries_native_model_request(monkeypatch):
    waits, requests = [], []

    async def fake_sleep(delay):
        waits.append(delay)

    monkeypatch.setattr("app.agent.provider.sleep", fake_sleep)

    def handler(request):
        requests.append(request)
        if len(requests) == 1:
            return httpx.Response(429, headers={"Retry-After": "2"})
        return httpx.Response(200, json={"choices": [{"message": {"tool_calls": [
            {"id": "groq_call", "type": "function", "function": {"name": "check_inventory", "arguments": "{}"}}
        ]}}]})

    provider = ChatCompletionsProvider("https://api.groq.com/openai/v1", "local-test-value",
                                      "openai/gpt-oss-120b", httpx.MockTransport(handler))
    result = asyncio.run(provider.tool_call("Check stock.", {}, DEFINITIONS, (), 10))
    assert result.name == "check_inventory"
    assert waits == [2]
    assert len(requests) == 2 and requests[0].url == requests[1].url
    assert requests[0].content == requests[1].content


def test_groq_rate_limit_beyond_budget_is_reported_without_retry():
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(429, headers={"Retry-After": "90"}, text="private provider payload")

    provider = ChatCompletionsProvider("https://api.groq.com/openai/v1", "local-test-value",
                                      "openai/gpt-oss-120b", httpx.MockTransport(handler))
    with pytest.raises(ProviderRateLimit, match="90 seconds") as error:
        asyncio.run(provider.tool_call("Check stock.", {}, DEFINITIONS, (), 2))
    assert len(requests) == 1
    assert "private provider payload" not in str(error.value)


def test_groq_uses_named_function_when_only_one_tool_is_available():
    tool = next(item for item in DEFINITIONS if item.name == "send_approved_invitation")

    def handler(request):
        body = loads(request.content)
        assert body["tool_choice"] == {"type": "function", "function": {"name": tool.name}}
        return httpx.Response(200, json={"choices": [{"message": {"tool_calls": [
            {"id": "groq_call", "type": "function", "function": {"name": tool.name, "arguments": ""}}
        ]}}]})

    provider = ChatCompletionsProvider("https://api.groq.com/openai/v1", "local-test-value",
                                      "openai/gpt-oss-120b", httpx.MockTransport(handler))
    result = asyncio.run(provider.tool_call("Use the tool.", {}, (tool,), (), 2))
    assert result == ToolCall("groq_call", tool.name, "{}")


@pytest.mark.parametrize("fault,expected", [
    (401, ProviderError),
    ("timeout", TimeoutError),
])
def test_provider_credentials_failure_and_http_timeout_are_not_retried(fault, expected):
    requests = []

    def handler(request):
        requests.append(request)
        if fault == "timeout":
            raise httpx.ReadTimeout("private transport text", request=request)
        return httpx.Response(fault, text="private provider payload")

    provider = ChatCompletionsProvider("https://api.groq.com/openai/v1", "local-test-value",
                                      "openai/gpt-oss-120b", httpx.MockTransport(handler))
    with pytest.raises(expected) as error:
        asyncio.run(provider.tool_call("Check stock.", {}, DEFINITIONS, (), 2))
    assert len(requests) == 1
    assert "private" not in str(error.value)
