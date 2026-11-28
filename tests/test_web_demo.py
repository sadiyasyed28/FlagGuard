"""Tests for the safe interactive web demo API, UI, and fixture adapter."""

from fastapi.testclient import TestClient

from app import app
from flagguard.demo_client import DemoFlagsmithClient

client = TestClient(app)


def test_health_is_explicitly_simulated_and_read_only():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "mode": "simulated-read-only-demo"}


def test_homepage_loads_and_references_api():
    response = client.get("/")
    assert response.status_code == 200
    assert "FlagGuard" in response.text
    assert "/api/demo/run" in response.text


def test_ready_scenario_uses_existing_deterministic_engine():
    response = client.post(
        "/api/demo/run",
        json={"request": "Prepare welcome_banner for production", "scenario": "ready"},
    )
    body = response.json()
    assert response.status_code == 200
    assert body["mode"] == "SIMULATED"
    assert body["verdict"]["verdict"] == "READY"
    assert body["proposal"] is not None
    assert body["rollout"] is not None
    assert body["rollback"] is not None
    assert body["receipt"]["verdict"] == "READY"
    assert body["safety"]["external_flagsmith_calls"] == 0
    assert body["safety"]["writes_allowed"] is False


def test_review_scenario_exposes_drift_and_unknown_experiment():
    response = client.post(
        "/api/demo/run",
        json={"request": "Prepare checkout_v2_3 for production", "scenario": "review"},
    )
    body = response.json()
    assert response.status_code == 200
    assert body["verdict"]["verdict"] == "REVIEW REQUIRED"
    statuses = {check["name"]: check["status"] for check in body["checks"]}
    assert statuses["Environment parity"] == "WARN"
    assert statuses["Experiment and variant awareness"] == "UNKNOWN"
    assert body["checks"][0]["why_it_matters"]
    assert body["receipt"]["approval_status"] == "NOT_REQUESTED (read-only)"


def test_blocked_scenario_stops_on_missing_fixture_flag():
    response = client.post(
        "/api/demo/run",
        json={"request": "Prepare checkout_v2_3 for production", "scenario": "blocked"},
    )
    body = response.json()
    assert response.status_code == 200
    assert body["verdict"]["verdict"] == "BLOCKED"
    assert len(body["checks"]) == 1
    assert body["checks"][0]["status"] == "FAIL"
    assert body["proposal"] is None


def test_ambiguous_request_asks_for_clarification():
    response = client.post(
        "/api/demo/run",
        json={"request": "Deploy everything", "scenario": "review"},
    )
    body = response.json()
    assert response.status_code == 200
    assert body["needs_clarification"] is True
    assert body["clarification_question"]


def test_validation_rejects_empty_oversized_and_invalid_scenario():
    assert client.post("/api/demo/run", json={"request": "   ", "scenario": "ready"}).status_code == 422
    assert client.post("/api/demo/run", json={"request": "x" * 301, "scenario": "ready"}).status_code == 422
    assert client.post("/api/demo/run", json={"request": "Prepare flag for production", "scenario": "live-write"}).status_code == 422


def test_demo_adapter_has_no_mutation_methods():
    fixture = DemoFlagsmithClient("ready")
    assert not hasattr(fixture, "enable_flag")
    assert not hasattr(fixture, "disable_flag")
    assert not hasattr(fixture, "update_flag")
