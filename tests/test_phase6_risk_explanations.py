"""Unit tests for Phase 6 actionable risk explanations and severity grouping."""

import json
from io import StringIO
from unittest.mock import MagicMock

from rich.console import Console

from flagguard.audit import AuditReport, group_findings_by_severity, render_terminal_summary
from flagguard.checks import (
    CheckStatus,
    check_environment_parity,
    check_experiment_and_variants,
    check_flag_existence_and_state,
    sort_checks_by_severity,
)
from flagguard.flagsmith_client import (
    ExperimentResult,
    FlagsmithNotFoundError,
    FlagState,
    VariantOption,
)
from flagguard.parser import OperationType, parse_request
from flagguard.verdict import Verdict, compute_verdict


def _state(env: str, enabled: bool, value: str = "control") -> FlagState:
    return FlagState(
        feature="checkout_v2_3",
        feature_id=307743,
        environment=env,
        type="multivariate",
        enabled=enabled,
        value=value,
        variants=[VariantOption(id=38380, key="one_click_checkout", value="one_click_checkout", weight=50)],
    )


def test_actionable_warning_includes_why_and_review_flag():
    dev = _state("Development", enabled=True, value="control")
    prod = _state("Production", enabled=False, value='"control"')
    chk = check_environment_parity(dev, prod, operation=OperationType.PREPARE_RELEASE)
    assert chk.status == CheckStatus.WARN
    assert chk.why_it_matters
    assert chk.recommended_action
    assert chk.human_review_required is True


def test_missing_experiment_data_honest_explanation():
    prod = _state("Production", enabled=False)
    exp = ExperimentResult(
        feature="checkout_v2_3",
        environment="Production",
        available=False,
        status="NO_DATA",
        note="No experiment data found",
    )
    chk = check_experiment_and_variants(prod, exp, operation=OperationType.PREPARE_RELEASE)
    assert chk.status == CheckStatus.UNKNOWN
    assert "no experiment" in chk.why_it_matters.lower()
    assert chk.human_review_required is True
    assert chk.evidence["winner"] is None


def test_critical_failure_structured_fields():
    client = MagicMock()
    client.get_flag_state.side_effect = FlagsmithNotFoundError("not found")
    chk, state = check_flag_existence_and_state("missing_flag", "production", client, project="56860")
    assert state is None
    assert chk.status == CheckStatus.FAIL
    assert chk.critical is True
    assert chk.why_it_matters
    assert chk.human_review_required is True
    assert compute_verdict([chk]).verdict == Verdict.BLOCKED


def test_severity_sorting_and_json_audit_findings_by_severity():
    dev = _state("Development", enabled=True)
    prod = _state("Production", enabled=False)
    c_exist, _ = check_flag_existence_and_state(
        "checkout_v2_3",
        "production",
        MagicMock(get_flag_state=MagicMock(return_value=prod)),
    )
    c_parity = check_environment_parity(dev, prod, operation=OperationType.PREPARE_RELEASE)
    c_exp = check_experiment_and_variants(
        prod,
        ExperimentResult(
            feature="checkout_v2_3",
            environment="Production",
            available=False,
            status="NO_DATA",
            note="No experiment data found",
        ),
    )
    ordered = sort_checks_by_severity([c_exist, c_parity, c_exp])
    assert [c.status for c in ordered] == [CheckStatus.WARN, CheckStatus.UNKNOWN, CheckStatus.PASS]

    grouped = group_findings_by_severity([c_exist, c_parity, c_exp])
    assert list(grouped.keys()) == ["WARNINGS (WARN)", "UNKNOWN / MISSING DATA", "PASSED"]

    report = AuditReport(
        request="Prepare checkout_v2_3 for production",
        parsed=parse_request("Prepare checkout_v2_3 for production"),
        checks=[c_exist, c_parity, c_exp],
        verdict=compute_verdict([c_exist, c_parity, c_exp]),
    )
    payload = json.loads(report.model_dump_json())
    assert "findings_by_severity" in payload
    assert payload["findings_by_severity"]["WARNINGS (WARN)"][0]["human_review_required"] is True

    buf = StringIO()
    render_terminal_summary(Console(file=buf, width=120, no_color=True), report)
    rendered = buf.getvalue()
    assert "Overall Verdict: REVIEW REQUIRED" in rendered
    assert "Why it matters:" in rendered
    assert "Findings (Highest Risk First)" in rendered
