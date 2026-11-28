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


def test_greeting_and_random_text_return_helpful_clarification_and_examples():
    for text in ("hi", "asdf random text 123"):
        response = client.post("/api/demo/run", json={"request": text, "scenario": "review"})
        body = response.json()
        assert response.status_code == 200
        assert body["needs_clarification"] is True
        assert body["clarification_question"]
        assert body["verdict"] is None
        assert body["receipt"]["flag"] == "unavailable"
        assert body["safety"]["external_flagsmith_calls"] == 0
        assert body["suggested_requests"] == [
            "Prepare checkout_v2_3 for production",
            "Audit checkout_v2_3 in production",
            "Compare development and production for checkout_v2_3",
            "Prepare a rollback for checkout_v2_3",
        ]


def test_missing_environment_asks_only_for_required_environment():
    prepare_resp = client.post(
        "/api/demo/run",
        json={"request": "Prepare checkout_v2_3", "scenario": "review"},
    ).json()
    assert prepare_resp["needs_clarification"] is True
    assert "target environment" in prepare_resp["clarification_question"].lower()
    assert "which flag" not in prepare_resp["clarification_question"].lower()

    audit_resp = client.post(
        "/api/demo/run",
        json={"request": "Audit checkout_v2_3", "scenario": "review"},
    ).json()
    assert audit_resp["needs_clarification"] is True
    assert "environment" in audit_resp["clarification_question"].lower()
    assert "which flag" not in audit_resp["clarification_question"].lower()

    compare_resp = client.post(
        "/api/demo/run",
        json={"request": "Compare development for checkout_v2_3", "scenario": "review"},
    ).json()
    assert compare_resp["needs_clarification"] is True
    assert "second environment" in compare_resp["clarification_question"].lower()
    assert "which flag" not in compare_resp["clarification_question"].lower()


def test_unknown_flag_explains_simulated_environment_without_real_account_claim():
    response = client.post(
        "/api/demo/run",
        json={"request": "Prepare nonexistent_flag for production", "scenario": "review"},
    )
    body = response.json()
    assert response.status_code == 200
    assert body["verdict"]["verdict"] == "BLOCKED"
    check = body["checks"][0]
    assert "simulated" in check["explanation"].lower()
    assert "spelling" in check["recommended_action"].lower()
    assert "fixture" in check["recommended_action"].lower()
    assert "create the flag in flagsmith" not in check["recommended_action"].lower()


def test_repeated_requests_return_fresh_receipts_without_staleness():
    first = client.post(
        "/api/demo/run",
        json={"request": "Prepare checkout_v2_3 for production", "scenario": "ready"},
    ).json()
    assert first["receipt"]["flag"] == "checkout_v2_3"
    assert first["receipt"]["verdict"] == "READY"

    second = client.post(
        "/api/demo/run",
        json={"request": "Audit welcome_banner in production", "scenario": "review"},
    ).json()
    assert second["receipt"]["flag"] == "welcome_banner"
    assert second["receipt"]["verdict"] == "REVIEW REQUIRED"

    third = client.post("/api/demo/run", json={"request": "hi", "scenario": "ready"}).json()
    assert third["needs_clarification"] is True
    assert third["receipt"]["flag"] == "unavailable"
    assert third["receipt"]["receipt_ref"] != second["receipt"]["receipt_ref"]
