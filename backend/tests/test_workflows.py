from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.adapters.demo import CEDAR, MEADOW
from app.config import Settings
from app.inventory.compatibility import potential_match
from app.main import create_app
from app.requests.models import BloodComponent as Component


def auth(actor):
    return {"Authorization": f"Bearer ripple-demo:{actor}"}


@pytest.fixture
def client():
    app = create_app(Settings(_env_file=None, environment="development", demo_mode=True))
    with TestClient(app, base_url="http://localhost", client=("127.0.0.1", 12345)) as client:
        yield client


def post(client, path, actor="hospital", body=None, key=None):
    return client.post(f"/api/v1{path}", headers={**auth(actor), "Idempotency-Key": key or str(uuid4())}, json=body)


def get(client, path, actor="hospital"):
    return client.get(f"/api/v1{path}", headers=auth(actor))


def update(client, path, body, actor="amina"):
    return client.put(f"/api/v1{path}", headers=auth(actor), json=body)


def success(response, status=200):
    assert response.status_code == status, response.text
    return response.json()


def create(client, **options):
    payload = {"hospital_id": str(CEDAR.id), "component": "red_cells", "blood_group_label": "O+",
               "quantity": 1, "urgency": "soon"} | options
    return success(post(client, "/requests", "patient", payload), 201)["id"]


def verify(client, path):
    return success(post(client, path + "/verification", body={"decision": "verify"}))


def inventory(client, path, outcome, **values):
    return post(client, path + "/inventory-check", body={"outcome": outcome, **values})


def confirm_use(client, path, unit):
    return post(client, path + "/utilization", body={"unit_id": unit, "confirmed": True})


def test_public_availability_filters_stock_without_exposing_private_records(client):
    payload = {"area": "  ISLAMABAD ", "blood_group": "O+", "component": "red_cells"}
    def search(**changes):
        response = client.post("/api/v1/blood-availability", json=payload | changes)
        assert response.headers["Cache-Control"] == "no-store"
        return success(response)

    assert search() == {"hospitals": [{"name": CEDAR.name, "area": CEDAR.area}], "fictional_demo": True}
    assert search(area="Rawalpindi")["hospitals"] == []
    assert search(blood_group="A+")["hospitals"] == []
    assert search(component="plasma")["hospitals"] == []
    path = "/requests/" + create(client, quantity=2)
    for unit in verify(client, path)["compatible_stock"]:
        success(inventory(client, path, "reserve", unit_id=unit["id"], confirmed=True))
    assert search()["hospitals"] == []


def test_demo_identity_is_loopback_and_production_fails_closed():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, environment="production", demo_mode=True)
    with pytest.raises(ValidationError):
        Settings(_env_file=None, environment="development", demo_mode=True, cors_origins=["https://ripple.example"])
    with TestClient(create_app(Settings(_env_file=None, environment="production", demo_mode=False))) as client:
        response = client.get("/api/v1/requests", headers={**auth("hospital"), "X-Role": "hospital"})
        assert response.status_code == 401
        assert response.json()["code"] == "unauthorized"
    app = create_app(Settings(_env_file=None, environment="development", demo_mode=True))
    with TestClient(app, base_url="http://localhost", client=("192.0.2.10", 12345)) as client:
        assert get(client, "/requests").status_code == 403
    with TestClient(app, base_url="http://demo.example", client=("127.0.0.1", 12345)) as client:
        assert get(client, "/requests").status_code == 403


@pytest.mark.parametrize(("component", "donor", "recipient", "expected"), [
    (Component.RED_CELLS, "O-", "A+", True),
    (Component.RED_CELLS, "O+", "A-", False),
    (Component.RED_CELLS, "AB+", "O+", False),
    (Component.PLASMA, "AB+", "O-", True),
    (Component.PLASMA, "O-", "AB+", False),
    (Component.PLATELETS, "A+", "A+", True),
    (Component.PLATELETS, "A-", "A+", False),
    (Component.PLATELETS, "O+", "A+", False),
    (Component.RED_CELLS, "unknown", "O+", False),
])
def test_component_candidate_filter(component, donor, recipient, expected):
    assert potential_match(component, donor, recipient) is expected


def test_request_validation_roles_scope_rejection_and_idempotency(client):
    payload = {"hospital_id": str(CEDAR.id), "component": "red_cells", "blood_group_label": "O+",
               "quantity": 2, "urgency": "urgent"}
    assert post(client, "/requests", "patient", payload | {"quantity": 0}).status_code == 422
    assert post(client, "/requests", "patient", payload | {"role": "hospital"}).status_code == 422
    assert post(client, "/requests", "amina", payload).status_code == 403
    original = success(post(client, "/requests", "patient", payload, key="same"), 201)
    assert success(post(client, "/requests", "patient", payload, key="same"), 201) == original
    assert post(client, "/requests", "patient", payload | {"quantity": 1}, key="same").status_code == 409
    path = "/requests/" + original["id"]
    assert get(client, path, "other-patient").status_code == 404
    assert get(client, path, "other-hospital").status_code == 404
    assert post(client, path + "/verification", "patient", {"decision": "verify"}).status_code == 403
    assert post(client, path + "/verification", "other-hospital", {"decision": "verify"}).status_code == 404
    assert post(client, path + "/plans").status_code == 409
    assert success(post(client, path + "/verification", body={"decision": "reject"}))["status"] == "rejected"
    assert post(client, path + "/verification", body={"decision": "verify"}).status_code == 409
    owner = success(get(client, path, "patient"))
    assert "allocations" not in owner and "active_invitation" not in owner


def test_stock_scenario_partial_release_and_use(client):
    path = "/requests/" + create(client, quantity=2)
    stock = verify(client, path)["compatible_stock"]
    assert len(stock) == 2
    first, second = (unit["id"] for unit in stock)
    assert get(client, "/inventory", "patient").status_code == 403
    assert inventory(client, path, "unavailable").status_code == 409
    assert inventory(client, path, "reserve", unit_id=first, confirmed=False).status_code == 409
    assert success(inventory(client, path, "reserve", unit_id=first, confirmed=True))["allocated_quantity"] == 1
    assert inventory(client, path, "reserve", unit_id=first, confirmed=True).status_code == 409
    assert success(inventory(client, path, "release", unit_id=first))["allocated_quantity"] == 0
    assert inventory(client, path, "release", unit_id=first).status_code == 409
    for unit in (first, second):
        success(inventory(client, path, "reserve", unit_id=unit, confirmed=True))
    assert post(client, path + "/plans").status_code == 409
    success(confirm_use(client, path, first), 201)
    partial = success(get(client, path, "patient"))
    assert (partial["status"], partial["utilized_quantity"]) == ("verified", 1)
    assert confirm_use(client, path, first).status_code == 409
    assert post(client, path + "/cancel", "patient").status_code == 409
    success(confirm_use(client, path, second), 201)
    completed = success(get(client, path, "patient"))
    assert (completed["status"], completed["utilized_quantity"]) == ("fulfilled", 2)
    assert completed["gratitude_available"] is False
    assert success(get(client, "/me/notifications", "amina"))["items"] == []
    assert success(get(client, "/me/impact", "amina"))["items"] == []


@pytest.mark.parametrize(("decision", "status"), [("approve", "approved"), ("reject", "rejected")])
def test_in_app_scenario_first_declines_then_alternative_is_verified(client, decision, status):
    path = "/requests/" + create(client, quantity=3)
    stock = verify(client, path)["compatible_stock"]
    assert inventory(client, path, "unavailable").status_code == 409
    for unit in stock:
        success(inventory(client, path, "reserve", unit_id=unit["id"], confirmed=True))
        success(confirm_use(client, path, unit["id"]), 201)
    success(inventory(client, path, "unavailable"))
    ranked = success(get(client, path + "/candidates"))
    assert [item["name"] for item in ranked] == ["Amina", "Bilal"]
    assert "email" not in ranked[0]
    success(update(client, "/me/availability", {"available": False}))
    assert [item["name"] for item in success(get(client, path + "/candidates"))] == ["Bilal"]
    success(update(client, "/me/availability", {"available": True}))
    success(update(client, "/me/preliminary-eligibility", {"ready_for_screening": False}))
    assert [item["name"] for item in success(get(client, path + "/candidates"))] == ["Bilal"]
    success(update(client, "/me/preliminary-eligibility", {"ready_for_screening": True}))
    first_plan = "/plans/" + success(post(client, path + "/plans"), 201)["id"]
    assert post(client, path + "/plans").status_code == 409
    assert post(client, first_plan + "/dispatch").status_code == 409
    assert post(client, first_plan + "/decision", "amina", {"decision": "approve"}).status_code == 403
    success(post(client, first_plan + "/decision", body={"decision": "approve"}))
    success(update(client, "/me/outreach-consent", {"opted_in": False}))
    assert post(client, first_plan + "/dispatch").status_code == 409
    success(update(client, "/me/outreach-consent", {"opted_in": True}))
    first = success(post(client, first_plan + "/dispatch", key="first-message"), 201)
    assert success(post(client, first_plan + "/dispatch", key="first-message"), 201) == first
    assert post(client, first_plan + "/dispatch").status_code == 409
    notifications = success(get(client, "/me/notifications", "amina"))["items"]
    assert len(notifications) == 1 and "request_id" not in notifications[0] and "donor_id" not in notifications[0]
    first_path = "/invitations/" + first["id"]
    assert post(client, first_path + "/response", "bilal", {"decision": "accept"}).status_code == 404
    assert post(client, first_path + "/appointment", body={"appointment": "2099-01-01T10:00:00Z"}).status_code == 409
    success(post(client, first_path + "/response", "amina", {"decision": "decline"}))
    assert post(client, first_path + "/response", "amina", {"decision": "accept"}).status_code == 409
    assert [item["name"] for item in success(get(client, path + "/candidates"))] == ["Bilal"]
    second_plan = "/plans/" + success(post(client, path + "/plans"), 201)["id"]
    assert post(client, second_plan + "/dispatch").status_code == 409
    success(post(client, second_plan + "/decision", body={"decision": "approve"}))
    second = success(post(client, second_plan + "/dispatch"), 201)
    invitation = "/invitations/" + second["id"]
    success(post(client, invitation + "/response", "bilal", {"decision": "accept"}))
    [accepted] = success(get(client, "/me/journeys", "bilal"))["items"]
    assert [item["kind"] for item in accepted["milestones"]] == ["accepted"]
    assert accepted["certificate"] is None
    assert success(get(client, "/me/journeys", "amina"))["items"] == []
    assert get(client, "/me/journeys", "patient").status_code == 403
    assert post(client, invitation + "/appointment", body={"appointment": "2001-01-01T00:00:00Z"}).status_code == 409
    time = (datetime.now(UTC) + timedelta(days=1)).isoformat()
    appointment = success(post(client, invitation + "/appointment", body={"appointment": time}))
    assert success(post(client, invitation + "/appointment", body={"appointment": time})) == appointment
    eligibility = {"decision": "eligible"}
    assert post(client, invitation + "/eligibility", "unqualified", eligibility).status_code == 403
    trace = {"invitation_id": second["id"], "trace_code": "DEMO-DONATION", "confirmed": True}
    assert post(client, path + "/donations", body=trace).status_code == 409
    success(post(client, invitation + "/eligibility", body=eligibility))
    donation = success(post(client, path + "/donations", body=trace, key="collection"), 201)
    assert success(post(client, path + "/donations", body=trace, key="collection"), 201) == donation
    assert post(client, path + "/donations", body=trace).status_code == 409
    assert len(success(get(client, "/me/donations", "bilal"))["items"]) == 1
    assert success(get(client, "/me/impact", "bilal"))["items"] == []
    [collected] = success(get(client, "/me/journeys", "bilal"))["items"]
    assert [item["kind"] for item in collected["milestones"]] == ["accepted", "appointment", "collection", "allocation"]
    certificate = collected["certificate"]
    assert certificate["donor_name"] == "Bilal" and certificate["verification_status"] == "Collection verified"
    assert "patient_id" not in collected and "request_id" not in collected
    assert post(client, path + "/gratitude", "patient", {"template_id": "kindness"}).status_code == 409
    success(confirm_use(client, path, donation["unit_id"]), 201)
    assert success(get(client, path, "patient"))["status"] == "fulfilled"
    assert post(client, path + "/gratitude", "other-patient", {"template_id": "kindness"}).status_code == 404
    assert post(client, path + "/gratitude", "patient", {"template_id": "kindness", "text": "Private details"}).status_code == 422
    message = success(post(client, path + "/gratitude", "patient", {"template_id": "kindness"}), 201)
    assert post(client, path + "/gratitude", "patient", {"template_id": "kindness"}).status_code == 409
    assert success(get(client, "/me/impact", "bilal"))["items"][0]["gratitude"] is None
    assert success(get(client, "/gratitude/pending", "other-hospital"))["items"] == []
    assert get(client, "/gratitude/pending", "bilal").status_code == 403
    [pending] = success(get(client, "/gratitude/pending"))["items"]
    assert set(pending) == {"id", "message", "submitted_at", "status"}
    moderation = f'/gratitude/{message["id"]}/moderation'
    assert post(client, moderation, "other-hospital", {"decision": "approve"}).status_code == 404
    assert post(client, moderation, "bilal", {"decision": "approve"}).status_code == 403
    assert success(post(client, moderation, body={"decision": decision}))["status"] == status
    assert post(client, moderation, body={"decision": "approve"}).status_code == 409
    assert success(get(client, "/gratitude/pending"))["items"] == []
    impact = success(get(client, "/me/impact", "bilal"))["items"]
    assert len(impact) == 1 and "patient_id" not in impact[0]
    assert bool(impact[0]["gratitude"]) is (decision == "approve")
    [journey] = success(get(client, "/me/journeys", "bilal"))["items"]
    assert journey["milestones"][-1]["kind"] == "utilization"
    assert journey["certificate"] == certificate
    assert success(get(client, "/community/impact", "bilal")) == {
        "registered_donors": 2, "verified_donations": 1, "fulfilled_requests": 1,
        "verified_utilizations": 3, "fictional_demo": True,
    }
    assert success(get(client, "/me/impact", "amina"))["items"] == []
    assert get(client, "/audit-events", "patient").status_code == 403
    audit = success(get(client, "/audit-events?limit=50", "audit"))["items"]
    assert {"outreach_approved", "collection_verified", "utilization_verified", f"gratitude_{status}"} <= {event["action"] for event in audit}
    assert sum(event["action"] == "appointment_scheduled" for event in audit) == 1
    assert all("actor_id" not in event for event in audit)


def test_concurrent_stock_reservation_and_cancel(client):
    paths = ["/requests/" + create(client) for _ in range(2)]
    stock = [verify(client, path)["compatible_stock"] for path in paths]
    unit = stock[0][0]["id"]
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(lambda path: inventory(client, path, "reserve", unit_id=unit, confirmed=True), paths))
    assert sorted(response.status_code for response in responses) == [200, 409]
    winner = next(path for path, response in zip(paths, responses) if response.status_code == 200)
    success(post(client, winner + "/cancel", "patient"))
    assert any(item["id"] == unit for item in success(get(client, "/inventory"))["items"])
    assert success(get(client, "/inventory", "other-hospital"))["items"] == []
    assert create(client, hospital_id=str(MEADOW.id))
