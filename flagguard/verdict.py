"""Deterministic verdict engine for FlagGuard (plain Python, no LLM)."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field

from flagguard.checks import (
    CHECK_EXISTENCE,
    CHECK_EXPERIMENT,
    CHECK_PARITY,
    CheckResult,
    CheckStatus,
)
from flagguard.parser import OperationType

REQUIRED_CHECKS: tuple[str, ...] = (
    CHECK_EXISTENCE,
    CHECK_PARITY,
    CHECK_EXPERIMENT,
)

REQUIRED_CHECKS_BY_OPERATION: dict[OperationType, tuple[str, ...]] = {
    OperationType.PREPARE_RELEASE: (CHECK_EXISTENCE, CHECK_PARITY, CHECK_EXPERIMENT),
    OperationType.COMPARE: (CHECK_EXISTENCE, CHECK_PARITY),
    OperationType.AUDIT: (CHECK_EXISTENCE, CHECK_EXPERIMENT),
    OperationType.PREPARE_ROLLBACK: (CHECK_EXISTENCE, CHECK_EXPERIMENT),
}


class Verdict(str, Enum):
    READY = "READY"
    REVIEW_REQUIRED = "REVIEW REQUIRED"
    BLOCKED = "BLOCKED"


class VerdictResult(BaseModel):
    verdict: Verdict
    reasons: list[str] = Field(default_factory=list)


def compute_verdict(
    checks: list[CheckResult],
    operation: OperationType | None = None,
) -> VerdictResult:
    """Compute a deterministic release verdict from check results.

    Rules (PRD Section 8):
    - Any critical FAIL -> BLOCKED
    - Any WARN or UNKNOWN (and no critical FAIL) -> REVIEW REQUIRED
    - SKIP never counts as success; if any operation-required check is SKIP or missing, verdict cannot be READY
    - All operation-required checks PASS (and no FAIL/WARN/UNKNOWN) -> READY
    """
    by_name = {c.name: c for c in checks}
    required_checks = (
        REQUIRED_CHECKS_BY_OPERATION.get(operation, REQUIRED_CHECKS)
        if operation is not None
        else REQUIRED_CHECKS
    )

    critical_fails = [c for c in checks if c.status == CheckStatus.FAIL]
    if critical_fails:
        return VerdictResult(
            verdict=Verdict.BLOCKED,
            reasons=[f"{c.name}: {c.explanation}" for c in critical_fails],
        )

    reasons: list[str] = []

    for req_name in required_checks:
        req = by_name.get(req_name)
        if req is None:
            reasons.append(f"Required check '{req_name}' was not run.")
        elif req.status == CheckStatus.SKIP:
            reasons.append(f"Required check '{req_name}' was SKIPPED: {req.explanation}")

    for c in checks:
        if c.status in (CheckStatus.WARN, CheckStatus.UNKNOWN):
            reasons.append(f"{c.name} ({c.status.value}): {c.explanation}")

    if reasons:
        return VerdictResult(
            verdict=Verdict.REVIEW_REQUIRED,
            reasons=reasons,
        )

    return VerdictResult(
        verdict=Verdict.READY,
        reasons=["All required checks passed."],
    )

