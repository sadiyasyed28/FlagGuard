"""Unit tests for Phase 13 Release Safety Receipt."""

import json
from io import StringIO
from pathlib import Path

from rich.console import Console

from flagguard.approval import ApprovalRecord
from flagguard.audit import AuditReport, build_release_receipt, render_terminal_summary, write_audit_report
from flagguard.checks import CHECK_EXISTENCE, CHECK_EXPERIMENT, CHECK_PARITY, CheckResult, CheckStatus
from flagguard.flagsmith_client import FlagState, WriteExecutionResult
from flagguard.parser import parse_request
from flagguard.planner import ProposedAction, RollbackPlan
from flagguard.verdict import Verdict, VerdictResult


def test_blocked_receipt():
    report = AuditReport(
        request="Prepare missing_flag for production",
        parsed=parse_request("Prepare missing_flag for production"),
        checks=[
            CheckResult(
                name=CHECK_EXISTENCE,
                status=CheckStatus.FAIL,
                evidence={"flag": "missing_flag"},
                explanation="Not found",
                recommended_action="Create flag first.",
                critical=True,
            )
        ],
        verdict=VerdictResult(verdict=Verdict.BLOCKED, reasons=["Not found"]),
    )
    receipt = build_release_receipt(report)
    assert receipt.verdict == "BLOCKED"
    assert receipt.observed_pre_action_state is None
    assert receipt.executed_action == "NONE"
    assert receipt.read_back_verification == "NOT_APPLICABLE"
    assert receipt.rollback_info == "unavailable"


def test_review_required_and_read_only_receipt():
    report = AuditReport(
        request="Audit checkout_v2_3 in production",
        parsed=parse_request("Audit checkout_v2_3 in production"),
        checks=[
            CheckResult(
                name=CHECK_EXISTENCE,
                status=CheckStatus.PASS,
                evidence={"enabled": False, "value": "control", "type": "multivariate"},
                explanation="Exists",
                recommended_action="Proceed",
            ),
            CheckResult(
                name=CHECK_PARITY,
                status=CheckStatus.SKIP,
                evidence={},
                explanation="Skipped",
                recommended_action="Compare with staging",
            ),
            CheckResult(
                name=CHECK_EXPERIMENT,
                status=CheckStatus.UNKNOWN,
                evidence={},
                explanation="No experiment data",
                recommended_action="Verify manually",
            ),
        ],
        verdict=VerdictResult(verdict=Verdict.REVIEW_REQUIRED, reasons=["No experiment data"]),
    )
    receipt = build_release_receipt(report)
    assert receipt.verdict == "REVIEW REQUIRED"
    assert receipt.observed_pre_action_state == {"enabled": False, "value": "control", "type": "multivariate"}
    assert receipt.approval_status == "NOT_REQUESTED (read-only)"
    assert receipt.executed_action == "NONE"


def test_rejected_approval_receipt():
    parsed = parse_request("Prepare checkout_v2_3 for production")
    report = AuditReport(
        request=parsed.raw_request,
        parsed=parsed,
        verdict=VerdictResult(verdict=Verdict.REVIEW_REQUIRED, reasons=["Parity diff"]),
        proposed_action=ProposedAction(
            flag="checkout_v2_3",
            environment="Production",
            action_type="enable",
            current_config={"enabled": False},
            proposed_config={"enabled": True},
            cli_command="flagsmith flag enable checkout_v2_3 -p 56860 -e <ENV_KEY:Production> --yes --json",
            expected_impact="Enables flag",
        ),
        approval=ApprovalRecord(
            granted=False,
            typed_confirmation="no",
            expected_confirmation="checkout_v2_3 Production",
            flag="checkout_v2_3",
            environment="Production",
            operation="flagsmith flag enable ...",
            timestamp="2026-11-28T00:00:00Z",
            reason="Rejected",
        ),
        execution=WriteExecutionResult(attempted=False, success=False, verified=False),
    )
    receipt = build_release_receipt(report)
    assert "REJECTED" in receipt.approval_status
    assert receipt.executed_action == "NONE"
    assert receipt.read_back_verification == "NOT_APPLICABLE"


def test_approved_action_and_read_back_failure_receipts():
    parsed = parse_request("Prepare a rollback for checkout_v2_3 in development")
    prev = FlagState(feature="checkout_v2_3", environment="Development", enabled=True, value="control")
    post = FlagState(feature="checkout_v2_3", environment="Development", enabled=False, value="control")
    rollback = RollbackPlan(
        flag="checkout_v2_3",
        environment="Development",
        previous_config={"enabled": True},
        rollback_operation="flagsmith flag enable checkout_v2_3 -p 56860 -e <ENV_KEY:Development> --yes --json",
        expected_effect="Re-enables flag",
    )

    ok_report = AuditReport(
        request=parsed.raw_request,
        parsed=parsed,
        verdict=VerdictResult(verdict=Verdict.REVIEW_REQUIRED, reasons=["No experiment data"]),
        rollback_action=rollback,
        approval=ApprovalRecord(
            granted=True,
            typed_confirmation="checkout_v2_3 Development",
            expected_confirmation="checkout_v2_3 Development",
            flag="checkout_v2_3",
            environment="Development",
            operation="flagsmith flag disable ...",
            timestamp="2026-11-28T00:00:00Z",
            reason="Matched",
        ),
        execution=WriteExecutionResult(
            attempted=True,
            success=True,
            verified=True,
            operation="flagsmith flag disable checkout_v2_3 ...",
            previous_state=prev,
            post_write_state=post,
        ),
    )
    ok_receipt = build_release_receipt(ok_report)
    assert "GRANTED" in ok_receipt.approval_status
    assert ok_receipt.read_back_verification == "VERIFIED"
    assert "flagsmith flag enable" in ok_receipt.rollback_info

    fail_report = ok_report.model_copy(
        update={
            "receipt": None,
            "execution": WriteExecutionResult(
                attempted=True,
                success=False,
                verified=False,
                operation="flagsmith flag disable checkout_v2_3 ...",
                previous_state=prev,
                error="Read-back mismatch",
            ),
        }
    )
    fail_receipt = build_release_receipt(fail_report)
    assert fail_receipt.read_back_verification.startswith("FAILED")
    assert "Read-back mismatch" in fail_receipt.read_back_verification


def test_receipt_json_compatibility_and_terminal_render(tmp_path: Path):
    report = AuditReport(
        request="Audit checkout_v2_3 in production",
        parsed=parse_request("Audit checkout_v2_3 in production"),
        verdict=VerdictResult(verdict=Verdict.REVIEW_REQUIRED, reasons=["Parity skipped"]),
    )
    out_path = write_audit_report(report, reports_dir=tmp_path)
    loaded = json.loads(out_path.read_text(encoding="utf-8"))
    assert loaded["receipt"]["receipt_ref"] == out_path.name
    assert loaded["receipt"]["flag"] == "checkout_v2_3"

    # Backward compatibility with existing sample_audit_report.json
    sample_path = Path("examples/sample_audit_report.json")
    validated = AuditReport.model_validate_json(sample_path.read_text(encoding="utf-8"))
    assert validated.receipt is not None

    buf = StringIO()
    render_terminal_summary(Console(file=buf, width=120, no_color=True), report, report_path=out_path)
    rendered = buf.getvalue()
    assert "Release Safety Receipt" in rendered
    assert "Receipt Ref:" in rendered
    assert "Read-Back:" in rendered
