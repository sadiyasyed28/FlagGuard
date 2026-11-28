"""Comprehensive judge acceptance test matrix for FlagGuard operations, fixtures, and safety."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import app
from flagguard.agent import run_agent
from flagguard.checks import (
    CHECK_EXISTENCE,
    CHECK_EXPERIMENT,
    CHECK_PARITY,
    CHECK_RELEASE_CONTEXT,
    CheckStatus,
)
from flagguard.demo_client import DemoFlagsmithClient
from flagguard.parser import OperationType
from flagguard.verdict import Verdict

api_client = TestClient(app)


OPERATION_FIXTURE_MATRIX = [
    # READY fixture
    (
        "ready",
        "Prepare welcome_banner for production",
        OperationType.PREPARE_RELEASE,
        "welcome_banner",
        "staging",
        "production",
        Verdict.READY,
        {
            CHECK_EXISTENCE: CheckStatus.PASS,
            CHECK_PARITY: CheckStatus.PASS,
            CHECK_EXPERIMENT: CheckStatus.PASS,
            CHECK_RELEASE_CONTEXT: CheckStatus.SKIP,
        },
        3,
    ),
    (
        "ready",
        "Audit welcome_banner in production",
        OperationType.AUDIT,
        "welcome_banner",
        None,
        "production",
        Verdict.READY,
        {
            CHECK_EXISTENCE: CheckStatus.PASS,
            CHECK_PARITY: CheckStatus.SKIP,
            CHECK_EXPERIMENT: CheckStatus.PASS,
            CHECK_RELEASE_CONTEXT: CheckStatus.SKIP,
        },
        2,
    ),
    (
        "ready",
        "Compare development and production for welcome_banner",
        OperationType.COMPARE,
        "welcome_banner",
        "development",
        "production",
        Verdict.READY,
        {
            CHECK_EXISTENCE: CheckStatus.PASS,
            CHECK_PARITY: CheckStatus.PASS,
            CHECK_EXPERIMENT: CheckStatus.PASS,
            CHECK_RELEASE_CONTEXT: CheckStatus.SKIP,
        },
        3,
    ),
    (
        "ready",
        "Prepare a rollback for welcome_banner",
        OperationType.PREPARE_ROLLBACK,
        "welcome_banner",
        None,
        "production",
        Verdict.READY,
        {
            CHECK_EXISTENCE: CheckStatus.PASS,
            CHECK_PARITY: CheckStatus.SKIP,
            CHECK_EXPERIMENT: CheckStatus.PASS,
            CHECK_RELEASE_CONTEXT: CheckStatus.SKIP,
        },
        2,
    ),
    (
        "ready",
        "Prepare nonexistent_flag for production",
        OperationType.PREPARE_RELEASE,
        "nonexistent_flag",
        "staging",
        "production",
        Verdict.BLOCKED,
        {CHECK_EXISTENCE: CheckStatus.FAIL},
        1,
    ),
    # REVIEW fixture
    (
        "review",
        "Prepare checkout_v2_3 for production",
        OperationType.PREPARE_RELEASE,
        "checkout_v2_3",
        "staging",
        "production",
        Verdict.REVIEW_REQUIRED,
        {
            CHECK_EXISTENCE: CheckStatus.PASS,
            CHECK_PARITY: CheckStatus.WARN,
            CHECK_EXPERIMENT: CheckStatus.UNKNOWN,
            CHECK_RELEASE_CONTEXT: CheckStatus.SKIP,
        },
        3,
    ),
    (
        "review",
        "Audit checkout_v2_3 in production",
        OperationType.AUDIT,
        "checkout_v2_3",
        None,
        "production",
        Verdict.REVIEW_REQUIRED,
        {
            CHECK_EXISTENCE: CheckStatus.PASS,
            CHECK_PARITY: CheckStatus.SKIP,
            CHECK_EXPERIMENT: CheckStatus.UNKNOWN,
            CHECK_RELEASE_CONTEXT: CheckStatus.SKIP,
        },
        2,
    ),
    (
        "review",
        "Compare development and production for checkout_v2_3",
        OperationType.COMPARE,
        "checkout_v2_3",
        "development",
        "production",
        Verdict.REVIEW_REQUIRED,
        {
            CHECK_EXISTENCE: CheckStatus.PASS,
            CHECK_PARITY: CheckStatus.WARN,
            CHECK_EXPERIMENT: CheckStatus.UNKNOWN,
            CHECK_RELEASE_CONTEXT: CheckStatus.SKIP,
        },
        3,
    ),
    (
        "review",
        "Prepare a rollback for checkout_v2_3",
        OperationType.PREPARE_ROLLBACK,
        "checkout_v2_3",
        None,
        "production",
        Verdict.REVIEW_REQUIRED,
        {
            CHECK_EXISTENCE: CheckStatus.PASS,
            CHECK_PARITY: CheckStatus.SKIP,
            CHECK_EXPERIMENT: CheckStatus.UNKNOWN,
            CHECK_RELEASE_CONTEXT: CheckStatus.SKIP,
        },
        2,
    ),
    (
        "review",
        "Prepare nonexistent_flag for production",
        OperationType.PREPARE_RELEASE,
        "nonexistent_flag",
        "staging",
        "production",
        Verdict.BLOCKED,
        {CHECK_EXISTENCE: CheckStatus.FAIL},
        1,
    ),
    # BLOCKED fixture
    (
        "blocked",
        "Prepare checkout_v2_3 for production",
        OperationType.PREPARE_RELEASE,
        "checkout_v2_3",
        "staging",
        "production",
        Verdict.BLOCKED,
        {CHECK_EXISTENCE: CheckStatus.FAIL},
        1,
    ),
    (
        "blocked",
        "Audit checkout_v2_3 in production",
        OperationType.AUDIT,
        "checkout_v2_3",
        None,
        "production",
        Verdict.BLOCKED,
        {CHECK_EXISTENCE: CheckStatus.FAIL},
        1,
    ),
    (
        "blocked",
        "Compare development and production for checkout_v2_3",
        OperationType.COMPARE,
        "checkout_v2_3",
        "development",
        "production",
        Verdict.BLOCKED,
        {CHECK_EXISTENCE: CheckStatus.FAIL},
        1,
    ),
    (
        "blocked",
        "Prepare a rollback for checkout_v2_3",
        OperationType.PREPARE_ROLLBACK,
        "checkout_v2_3",
        None,
        "production",
        Verdict.BLOCKED,
        {CHECK_EXISTENCE: CheckStatus.FAIL},
        1,
    ),
    (
        "blocked",
        "Prepare nonexistent_flag for production",
        OperationType.PREPARE_RELEASE,
        "nonexistent_flag",
        "staging",
        "production",
        Verdict.BLOCKED,
        {CHECK_EXISTENCE: CheckStatus.FAIL},
        1,
    ),
]


@pytest.mark.parametrize(
    "scenario,request_text,expected_op,expected_flag,expected_src,expected_tgt,expected_verdict,expected_statuses,expected_calls",
    OPERATION_FIXTURE_MATRIX,
)
def test_operation_fixture_agent_and_api_matrix(
    scenario,
    request_text,
    expected_op,
    expected_flag,
    expected_src,
    expected_tgt,
    expected_verdict,
    expected_statuses,
    expected_calls,
):
    demo_client = DemoFlagsmithClient(scenario=scenario)
    agent_res = run_agent(request_text, demo_client, project=demo_client.PROJECT_LABEL)

    assert agent_res.needs_clarification is False
    assert agent_res.parsed.operation == expected_op
    assert agent_res.parsed.flag == expected_flag
    assert agent_res.parsed.source_environment == expected_src
    assert agent_res.parsed.target_environment == expected_tgt
    assert agent_res.verdict is not None
    assert agent_res.verdict.verdict == expected_verdict
    assert len(agent_res.tool_calls) == expected_calls

    actual_statuses = {c.name: c.status for c in agent_res.checks}
    assert actual_statuses == expected_statuses
    for c in agent_res.checks:
        assert c.explanation

    # Verify the web demo API produces the exact same verdict, checks, and matching receipt
    resp = api_client.post("/api/demo/run", json={"request": request_text, "scenario": scenario})
    assert resp.status_code == 200
    body = resp.json()
    assert body["verdict"]["verdict"] == expected_verdict.value
    assert body["receipt"]["verdict"] == expected_verdict.value
    assert body["receipt"]["flag"] == expected_flag
    assert body["receipt"]["environment"] == expected_tgt
    assert body["safety"]["external_flagsmith_calls"] == 0
    assert body["safety"]["writes_allowed"] is False


@pytest.mark.parametrize(
    "bad_request",
    [
        "hi",
        "Prepare checkout_v2_3",
        "Compare development for checkout_v2_3",
        "Deploy everything to production",
        "",
        "   ",
    ],
)
@pytest.mark.parametrize("scenario", ["ready", "review", "blocked"])
def test_request_quality_clarification_zero_tool_calls(bad_request, scenario):
    demo_client = DemoFlagsmithClient(scenario=scenario)
    res = run_agent(bad_request, demo_client, project=demo_client.PROJECT_LABEL)
    assert res.needs_clarification is True
    assert res.clarification_question
    assert res.tool_calls == []
    assert res.verdict is None
    assert res.proposed_action is None


def test_missing_environment_in_request_targets_invalid_env_blocked():
    demo_client = DemoFlagsmithClient(scenario="ready")
    res = run_agent("Audit welcome_banner in qa_unknown", demo_client, project=demo_client.PROJECT_LABEL)
    assert res.verdict is not None
    assert res.verdict.verdict == Verdict.BLOCKED
    assert len(res.checks) == 1
    assert res.checks[0].status == CheckStatus.FAIL
    assert "qa_unknown" in res.checks[0].explanation
    assert len(res.tool_calls) == 1

