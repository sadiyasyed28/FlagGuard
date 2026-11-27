"""Unit tests for flagguard.planner, flagguard.approval, and flagguard.audit."""

import json
from pathlib import Path
from unittest.mock import MagicMock

from flagguard.approval import ApprovalRecord, execute_approved_action, request_approval, verify_approval
from flagguard.audit import AuditReport, sanitize_report_json, write_audit_report
from flagguard.checks import CheckResult, CheckStatus
from flagguard.flagsmith_client import FlagsmithError, FlagState, VariantOption
from flagguard.parser import parse_request
from flagguard.planner import build_plans
from flagguard.verdict import Verdict, VerdictResult


def _prod_state(enabled: bool | None = False) -> FlagState:
    return FlagState(
        feature="checkout_v2_3",
        feature_id=307743,
        environment="Production",
        type="multivariate",
        enabled=enabled,
        value="control",
        variants=[VariantOption(id=38380, key="one_click_checkout", value="one_click_checkout", weight=50)],
    )


def test_planner_marks_unverified_rollback_when_enabled_missing():
    parsed = parse_request("Prepare checkout_v2_3 for production")
    proposal, rollout, rollback = build_plans(parsed, _prod_state(enabled=None), project="56860")
    assert proposal is not None
    assert rollout is not None
    assert rollback is not None
    assert rollback.verified_previous_state is False
    assert "not fully verified" in (rollback.limitation or "").lower()


def test_approval_exact_matching_and_rejection():
    parsed = parse_request("Prepare checkout_v2_3 for production")
    proposal, _, rollback = build_plans(parsed, _prod_state(enabled=False), project="56860")
    assert proposal is not None

    rejected = request_approval(proposal, rollback=rollback, input_fn=lambda _: "yes")
    assert rejected.granted is False
    assert verify_approval(rejected, proposal) is False

    wrong_flag = request_approval(proposal, rollback=rollback, input_fn=lambda _: "other_flag Production")
    assert wrong_flag.granted is False

    approved = request_approval(proposal, rollback=rollback, input_fn=lambda _: "checkout_v2_3 production")
    assert approved.granted is True
    assert verify_approval(approved, proposal) is True


def test_rejected_approval_causes_no_write():
    parsed = parse_request("Prepare checkout_v2_3 for production")
    proposal, _, rollback = build_plans(parsed, _prod_state(enabled=False), project="56860")
    assert proposal is not None
    rejected = request_approval(proposal, rollback=rollback, input_fn=lambda _: "prepare the release")

    client = MagicMock()
    exec_res = execute_approved_action(client, proposal, rejected, project="56860")
    assert exec_res.attempted is False
    assert exec_res.success is False
    client.enable_flag.assert_not_called()


def test_failed_write_does_not_retry_automatically():
    parsed = parse_request("Prepare checkout_v2_3 for production")
    proposal, _, rollback = build_plans(parsed, _prod_state(enabled=False), project="56860")
    assert proposal is not None
    approved = request_approval(proposal, rollback=rollback, input_fn=lambda _: "checkout_v2_3 Production")

    client = MagicMock()
    client.get_flag_state.return_value = _prod_state(enabled=False)
    client.enable_flag.side_effect = FlagsmithError("API 500 error")

    exec_res = execute_approved_action(client, proposal, approved, project="56860")
    assert exec_res.attempted is True
    assert exec_res.success is False
    assert exec_res.verified is False
    assert client.enable_flag.call_count == 1


def test_write_read_back_verification():
    parsed = parse_request("Prepare checkout_v2_3 for production")
    proposal, _, rollback = build_plans(parsed, _prod_state(enabled=False), project="56860")
    assert proposal is not None
    approved = request_approval(proposal, rollback=rollback, input_fn=lambda _: "checkout_v2_3 Production")

    client = MagicMock()
    client.get_flag_state.side_effect = [_prod_state(enabled=False), _prod_state(enabled=True)]
    client.enable_flag.return_value = '{"enabled": true}'

    exec_res = execute_approved_action(client, proposal, approved, project="56860")
    assert exec_res.attempted is True
    assert exec_res.success is True
    assert exec_res.verified is True
    assert exec_res.post_write_state is not None
    assert exec_res.post_write_state.enabled is True


def test_audit_report_json_and_secret_redaction(tmp_path: Path):
    parsed = parse_request("Audit checkout_v2_3 in production")
    report = AuditReport(
        request="Audit checkout_v2_3 in production",
        parsed=parsed,
        checks=[
            CheckResult(
                name="Flag existence and state",
                status=CheckStatus.PASS,
                evidence={"note": "Api-Key secret_token_123"},
                explanation="ok",
                recommended_action="none",
            )
        ],
        verdict=VerdictResult(verdict=Verdict.REVIEW_REQUIRED, reasons=["parity skipped"]),
        approval=ApprovalRecord(
            granted=False,
            typed_confirmation="no",
            expected_confirmation="checkout_v2_3 Production",
            flag="checkout_v2_3",
            environment="Production",
            operation="none",
            timestamp="2026-11-28T00:00:00Z",
            reason="rejected",
        ),
    )
    raw = sanitize_report_json(report)
    assert "secret_token_123" not in raw
    assert "[REDACTED]" in raw

    out_path = write_audit_report(report, reports_dir=tmp_path)
    assert out_path.exists()
    loaded = json.loads(out_path.read_text(encoding="utf-8"))
    assert loaded["verdict"]["verdict"] == "REVIEW REQUIRED"
    assert loaded["approval"]["granted"] is False

