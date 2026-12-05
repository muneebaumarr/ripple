from uuid import UUID

from fastapi.testclient import TestClient
from pydantic import AnyHttpUrl

from app.config import Settings
from app.main import create_app


def test_health():
    with TestClient(create_app()) as client:
        response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "ripple"}
    assert UUID(response.headers["x-correlation-id"]).version == 4


def test_http_errors_share_the_error_contract():
    with TestClient(create_app()) as client:
        missing = client.get("/api/v1/missing")
        wrong_method = client.post("/api/v1/health")

    assert missing.status_code == 404
    assert missing.json() == {
        "code": "not_found",
        "message": "Not Found",
        "correlation_id": missing.headers["x-correlation-id"],
    }
    assert wrong_method.status_code == 405
    assert wrong_method.json()["code"] == "method_not_allowed"
    assert wrong_method.headers["allow"] == "GET"


def test_only_configured_origins_get_cors_access():
    allowed = "http://localhost:5199"
    settings = Settings(_env_file=None, cors_origins=(AnyHttpUrl(allowed),))
    with TestClient(create_app(settings)) as client:
        accepted = client.get("/api/v1/health", headers={"Origin": allowed})
        denied = client.get("/api/v1/health", headers={"Origin": "https://example.com"})
        preflight = client.options(
            "/api/v1/health",
            headers={"Origin": allowed, "Access-Control-Request-Method": "GET"},
        )

    assert accepted.headers["access-control-allow-origin"] == allowed
    assert accepted.headers["access-control-expose-headers"] == "X-Correlation-ID"
    assert "access-control-allow-origin" not in denied.headers
    assert preflight.status_code == 200
    assert preflight.headers["access-control-allow-origin"] == allowed


def test_unhandled_errors_are_safe_and_keep_cors_headers():
    app = create_app(Settings(_env_file=None, cors_origins=(AnyHttpUrl("http://127.0.0.1:5173"),)))

    @app.get("/broken")
    def broken():
        raise RuntimeError("private details")

    with TestClient(app) as client:
        response = client.get("/broken", headers={"Origin": "http://127.0.0.1:5173"})

    assert response.status_code == 500
    assert response.json()["code"] == "internal_error"
    assert response.json()["correlation_id"] == response.headers["x-correlation-id"]
    assert "private details" not in response.text
    assert response.headers["access-control-allow-origin"] == "http://127.0.0.1:5173"


def test_validation_errors_do_not_echo_client_input():
    app = create_app()

    @app.get("/numbers/{number}")
    def number_route(number: int):
        return {"number": number}

    with TestClient(app) as client:
        response = client.get("/numbers/private-input")

    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"
    assert "private-input" not in response.text
