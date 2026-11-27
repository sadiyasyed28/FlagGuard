"""Unit tests for flagguard.verdict."""

from flagguard.checks import (
    CHECK_EXISTENCE,
    CHECK_EXPERIMENT,
    CHECK_PARITY,
    CHECK_RELEASE_CONTEXT,
    CheckResult,
    CheckStatus,
)
from flagguard.verdict import Verdict, compute_verdict


def _chk(name: str, status: CheckStatus, critical: bool = False) -> CheckResult:
    return CheckResult(
        name=name,
        status=status,
        evidence={},
        explanation=f"{name}={status.value}",
        recommended_action="none",
        critical=critical,
    )


def test_verdict_blocked_on_critical_fail():
    checks = [_chk(CHECK_EXISTENCE, CheckStatus.FAIL, critical=True)]
    res = compute_verdict(checks)
    assert res.verdict == Verdict.BLOCKED


def test_verdict_review_required_on_warn_or_unknown():
    checks = [
        _chk(CHECK_EXISTENCE, CheckStatus.PASS),
        _chk(CHECK_PARITY, CheckStatus.WARN),
        _chk(CHECK_EXPERIMENT, CheckStatus.UNKNOWN),
        _chk(CHECK_RELEASE_CONTEXT, CheckStatus.SKIP),
    ]
    res = compute_verdict(checks)
    assert res.verdict == Verdict.REVIEW_REQUIRED


def test_verdict_ready_when_all_required_pass_and_optional_skip():
    checks = [
        _chk(CHECK_EXISTENCE, CheckStatus.PASS),
        _chk(CHECK_PARITY, CheckStatus.PASS),
        _chk(CHECK_EXPERIMENT, CheckStatus.PASS),
        _chk(CHECK_RELEASE_CONTEXT, CheckStatus.SKIP),
    ]
    res = compute_verdict(checks)
    assert res.verdict == Verdict.READY


def test_required_check_skip_never_ready():
    checks = [
        _chk(CHECK_EXISTENCE, CheckStatus.PASS),
        _chk(CHECK_PARITY, CheckStatus.SKIP),
        _chk(CHECK_EXPERIMENT, CheckStatus.PASS),
    ]
    res = compute_verdict(checks)
    assert res.verdict == Verdict.REVIEW_REQUIRED


def test_verdict_is_deterministic():
    checks = [
        _chk(CHECK_EXISTENCE, CheckStatus.PASS),
        _chk(CHECK_PARITY, CheckStatus.WARN),
        _chk(CHECK_EXPERIMENT, CheckStatus.UNKNOWN),
    ]
    first = compute_verdict(checks)
    second = compute_verdict(checks)
    assert first == second

