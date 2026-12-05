from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient

from app.adapters.demo import DemoIdentity
from app.adapters.memory import InMemoryStore
from app.adapters.supabase_auth import SupabaseIdentity
from app.config import Settings
from app.coordination.models import Actor, Role
from app.coordination.service import WorkflowError
from app.main import create_app


URL = "https://ripple-test.supabase.co"
KEY = "sb_publishable_example"


class ActorDirectory:
    def __init__(self, actor):
        self.actor = actor
        self.calls = []

    def get_actor(self, user_id):
        self.calls.append(user_id)
        return self.actor


def test_verified_user_id_uses_trusted_roles_and_checks_lookup_ownership():
    user_id = uuid4()
    directory = ActorDirectory(Actor(id=user_id, role=Role.PATIENT))

    def reply(request):
        assert str(request.url) == URL + "/auth/v1/user"
        assert request.headers["apikey"] == KEY
        assert request.headers["Authorization"] == "Bearer session-token"
        return httpx.Response(200, json={
            "id": str(user_id),
            "app_metadata": {"role": "hospital"},
            "user_metadata": {"role": "hospital", "qualified": True},
        })

    verifier = SupabaseIdentity(URL, KEY, directory, httpx.MockTransport(reply))
    actor = verifier.resolve("session-token")
    assert directory.calls == [user_id]
    assert actor.role == Role.PATIENT
    assert actor.hospital_id is None and not actor.qualified

    directory.actor = Actor(id=uuid4(), role=Role.STAFF, hospital_id=uuid4(), qualified=True)
    assert verifier.resolve("session-token") is None
    directory.actor = None
    assert verifier.resolve("session-token") is None


@pytest.mark.parametrize("status", [401, 403])
def test_auth_rejection_stops_before_profile_lookup(status):
    directory = ActorDirectory(None)
    verifier = SupabaseIdentity(URL, KEY, directory, httpx.MockTransport(lambda _: httpx.Response(status)))
    assert verifier.resolve("expired-token") is None
    assert directory.calls == []


@pytest.mark.parametrize("status,payload", [(302, {}), (503, {}), (200, {"id": "invalid"})])
def test_auth_failure_returns_safe_dependency_error(status, payload):
    directory = ActorDirectory(None)
    requests = []

    def reply(request):
        requests.append(request.url)
        return httpx.Response(status, json=payload, headers={"Location": "https://other.example"})

    verifier = SupabaseIdentity(URL, KEY, directory, httpx.MockTransport(reply))
    with pytest.raises(WorkflowError) as result:
        verifier.resolve("session-token")
    assert result.value.status == 503
    assert directory.calls == [] and len(requests) == 1


def test_production_refuses_memory_and_demo_identity():
    settings = Settings(_env_file=None, environment="production")
    with pytest.raises(ValueError, match="persistent repository"):
        create_app(settings, store=InMemoryStore())
    with pytest.raises(ValueError, match="non-demo identity"):
        create_app(settings, identity=DemoIdentity())


def test_production_liveness_does_not_imply_readiness():
    class TestIdentity:
        def resolve(self, token):
            return Actor(id=uuid4(), role=Role.PATIENT) if token == "verified" else None

    settings = Settings(_env_file=None, environment="production", cors_origins=("https://ripple.example",))
    with TestClient(create_app(settings, identity=TestIdentity())) as client:
        assert client.get("/api/v1/health").status_code == 200
        response = client.get("/api/v1/ready")
        assert response.status_code == 503 and response.json()["code"] == "deployment_not_configured"
        response = client.get("/api/v1/requests", headers={"Authorization": "Bearer verified"})
        assert response.status_code == 503 and response.json()["code"] == "persistence_unavailable"
        assert client.get("/api/v1/requests", headers={"Authorization": "Bearer ripple-demo:patient"}).status_code == 401


def test_local_development_memory_remains_ready():
    with TestClient(create_app(Settings(_env_file=None, environment="development"))) as client:
        assert client.get("/api/v1/ready").status_code == 200


def test_supabase_configuration_validates_origin_and_key_type():
    with pytest.raises(ValueError, match="HTTPS project URL"):
        Settings(_env_file=None, supabase_url=URL + "/auth/v1", supabase_publishable_key=KEY)
    with pytest.raises(ValueError, match="publishable key"):
        Settings(_env_file=None, supabase_url=URL, supabase_publishable_key="sb_secret_invalid")


def test_hosted_auth_without_database_is_unready_even_in_development():
    settings = Settings(_env_file=None, environment="development", supabase_url=URL, supabase_publishable_key=KEY)
    with TestClient(create_app(settings)) as client:
        assert client.get("/api/v1/ready").status_code == 503
        assert client.get("/api/v1/me", headers={"Authorization": "Bearer ripple-demo:hospital"}).status_code == 401
    with pytest.raises(ValueError, match="Local demo identity"):
        Settings(_env_file=None, environment="development", demo_mode=True, database_url="postgresql://example/test")
