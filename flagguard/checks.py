"""Deterministic release-safety checks for FlagGuard."""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from flagguard.flagsmith_client import (
    ExperimentResult,
    FlagsmithClient,
    FlagsmithError,
    FlagsmithNotFoundError,
    FlagState,
    InvalidEnvironmentError,
)
from flagguard.parser import OperationType


class CheckStatus(str, Enum):
    PASS = "PASS"
    WARN = "WARN"
    FAIL = "FAIL"
    UNKNOWN = "UNKNOWN"
    SKIP = "SKIP"


class CheckResult(BaseModel):
    name: str
    status: CheckStatus
    evidence: dict[str, Any] = Field(default_factory=dict)
    explanation: str
    why_it_matters: str = ""
    recommended_action: str
    human_review_required: bool = False
    critical: bool = False


SEVERITY_ORDER: dict[CheckStatus, int] = {
    CheckStatus.FAIL: 0,
    CheckStatus.WARN: 1,
    CheckStatus.UNKNOWN: 2,
    CheckStatus.SKIP: 3,
    CheckStatus.PASS: 4,
}


def sort_checks_by_severity(checks: list[CheckResult]) -> list[CheckResult]:
    """Return checks ordered from highest risk (FAIL) to lowest (PASS)."""
    return sorted(checks, key=lambda c: SEVERITY_ORDER.get(c.status, 99))


CHECK_EXISTENCE = "Flag existence and state"
CHECK_PARITY = "Environment parity"
CHECK_EXPERIMENT = "Experiment and variant awareness"
CHECK_RELEASE_CONTEXT = "Release context"


def check_flag_existence_and_state(
    flag_name: str,
    target_env: str,
    client: FlagsmithClient,
    project: str | int | None = None,
) -> tuple[CheckResult, FlagState | None]:
    """Check 1: Verify flag exists, target environment is valid, and state/value are retrievable."""
    try:
        state = client.get_flag_state(flag_name, target_env, project=project)
    except InvalidEnvironmentError as exc:
        return (
            CheckResult(
                name=CHECK_EXISTENCE,
                status=CheckStatus.FAIL,
                evidence={"flag": flag_name, "target_environment": target_env, "error": str(exc)},
                explanation=f"Target environment '{target_env}' is invalid: {exc}",
                why_it_matters="Cannot safely inspect or modify a non-existent environment in Flagsmith.",
                recommended_action="Verify the environment name in Flagsmith and retry with a valid environment.",
                human_review_required=True,
                critical=True,
            ),
            None,
        )
    except FlagsmithNotFoundError as exc:
        if getattr(client, "is_simulated", False):
            explanation = (
                f"Flag '{flag_name}' was not found in the selected simulated '{target_env}' environment."
            )
            recommended_action = (
                "Check the flag name spelling or select the READY or REVIEW scenario fixture."
            )
        else:
            explanation = f"Flag '{flag_name}' was not found in '{target_env}': {exc}"
            recommended_action = "Create the flag in Flagsmith or check the flag name for typos."
        return (
            CheckResult(
                name=CHECK_EXISTENCE,
                status=CheckStatus.FAIL,
                evidence={"flag": flag_name, "target_environment": target_env, "error": str(exc)},
                explanation=explanation,
                why_it_matters="Promoting or rolling back a flag that does not exist in the target environment will fail or target the wrong feature.",
                recommended_action=recommended_action,
                human_review_required=True,
                critical=True,
            ),
            None,
        )
    except FlagsmithError as exc:
        return (
            CheckResult(
                name=CHECK_EXISTENCE,
                status=CheckStatus.FAIL,
                evidence={"flag": flag_name, "target_environment": target_env, "error": str(exc)},
                explanation=f"Could not retrieve flag '{flag_name}' in '{target_env}': {exc}",
                why_it_matters="Without live Flagsmith state, any release decision would be unverified.",
                recommended_action="Verify Flagsmith CLI authentication and connectivity.",
                human_review_required=True,
                critical=True,
            ),
            None,
        )

    return (
        CheckResult(
            name=CHECK_EXISTENCE,
            status=CheckStatus.PASS,
            evidence={
                "flag": state.feature,
                "environment": state.environment,
                "type": state.type,
                "enabled": state.enabled,
                "value": state.value,
            },
            explanation=(
                f"Flag '{state.feature}' exists in '{state.environment}' "
                f"(enabled={state.enabled}, value={state.value!r})."
            ),
            why_it_matters="Confirms the target flag and environment exist so parity and variant checks apply to real Flagsmith state.",
            recommended_action="Proceed to parity and experiment checks.",
            human_review_required=False,
            critical=False,
        ),
        state,
    )


def _variants_map(state: FlagState) -> dict[str, dict[str, Any]]:
    return {v.key: {"value": v.value, "weight": v.weight} for v in state.variants}


def check_environment_parity(
    source_state: FlagState | None,
    target_state: FlagState,
    operation: OperationType | None = None,
    source_error: str | None = None,
) -> CheckResult:
    """Check 2: Compare staging/source and production/target enabled state, value, and variants."""
    if source_state is None:
        parity_required = operation in (None, OperationType.PREPARE_RELEASE, OperationType.COMPARE)
        if source_error:
            explanation = f"Source environment comparison data unavailable ({source_error})."
            why = "Without source environment data, configuration drift between environments cannot be verified."
            review_req = True
        elif not parity_required and operation is not None:
            explanation = f"Environment parity skipped (not required for '{operation.value}' without a source environment)."
            why = "Parity comparison is optional for single-environment audits and rollbacks."
            review_req = False
        else:
            explanation = f"No source environment provided to compare against '{target_state.environment}'."
            why = "Without a source environment comparison, configuration drift between staging and production cannot be detected."
            review_req = True

        return CheckResult(
            name=CHECK_PARITY,
            status=CheckStatus.SKIP,
            evidence={
                "target": {
                    "environment": target_state.environment,
                    "enabled": target_state.enabled,
                    "value": target_state.value,
                },
                "source_error": source_error,
            },
            explanation=explanation,
            why_it_matters=why,
            recommended_action="Specify a source environment (e.g., Development/Staging) if parity comparison is needed.",
            human_review_required=review_req,
            critical=False,
        )

    differences: list[dict[str, Any]] = []
    if source_state.enabled != target_state.enabled:
        differences.append(
            {
                "field": "enabled",
                source_state.environment: source_state.enabled,
                target_state.environment: target_state.enabled,
            }
        )
    if source_state.value != target_state.value:
        differences.append(
            {
                "field": "value",
                source_state.environment: source_state.value,
                target_state.environment: target_state.value,
            }
        )
    if source_state.type != target_state.type:
        differences.append(
            {
                "field": "type",
                source_state.environment: source_state.type,
                target_state.environment: target_state.type,
            }
        )

    src_vars = _variants_map(source_state)
    tgt_vars = _variants_map(target_state)
    if src_vars != tgt_vars:
        differences.append(
            {
                "field": "variants",
                source_state.environment: src_vars,
                target_state.environment: tgt_vars,
            }
        )

    evidence = {
        "source": {
            "environment": source_state.environment,
            "enabled": source_state.enabled,
            "value": source_state.value,
            "type": source_state.type,
            "variants": src_vars,
        },
        "target": {
            "environment": target_state.environment,
            "enabled": target_state.enabled,
            "value": target_state.value,
            "type": target_state.type,
            "variants": tgt_vars,
        },
        "differences": differences,
    }

    if not differences:
        return CheckResult(
            name=CHECK_PARITY,
            status=CheckStatus.PASS,
            evidence=evidence,
            explanation=(
                f"'{source_state.environment}' and '{target_state.environment}' match on "
                f"enabled={target_state.enabled}, value={target_state.value!r}, and variants."
            ),
            why_it_matters="Source and target environments match, reducing the chance of unexpected behavior changes on release.",
            recommended_action="No environment drift detected.",
            human_review_required=False,
            critical=False,
        )

    diff_fields = ", ".join(d["field"] for d in differences)
    op_note = (
        f" for requested operation '{operation.value}'"
        if operation is not None
        else ""
    )
    return CheckResult(
        name=CHECK_PARITY,
        status=CheckStatus.WARN,
        evidence=evidence,
        explanation=(
            f"Differences found between '{source_state.environment}' and '{target_state.environment}' "
            f"on [{diff_fields}]{op_note}. Confirm these differences are intentional before changing '{target_state.environment}'."
        ),
        why_it_matters="Environment differences mean the target environment will behave differently from source unless aligned intentionally.",
        recommended_action="Review the exact per-environment values and confirm the intended target state.",
        human_review_required=True,
        critical=False,
    )


def check_experiment_and_variants(
    target_state: FlagState,
    experiment_result: ExperimentResult | None,
    operation: OperationType | None = None,
) -> CheckResult:
    """Check 3: Report multivariate options/weights and experiment status, falling back to UNKNOWN if unavailable."""
    variants_evidence = [
        {"key": v.key, "value": v.value, "weight": v.weight}
        for v in target_state.variants
    ]
    is_multivariate = target_state.type == "multivariate" or bool(variants_evidence)

    if not is_multivariate and (experiment_result is None or not experiment_result.available):
        return CheckResult(
            name=CHECK_EXPERIMENT,
            status=CheckStatus.PASS,
            evidence={"type": target_state.type, "variants": []},
            explanation=f"Flag '{target_state.feature}' is a standard (non-multivariate) flag with no active experiment.",
            why_it_matters="No active experiment split will be disrupted by the requested change.",
            recommended_action="No experiment split to preserve.",
            human_review_required=False,
            critical=False,
        )

    exp_evidence: dict[str, Any] = {
        "type": target_state.type,
        "variants": variants_evidence,
        "experiment_available": bool(experiment_result and experiment_result.available),
        "experiment_status": experiment_result.status if experiment_result else "UNAVAILABLE",
        "winner": experiment_result.winner if experiment_result else None,
        "chance_to_win": experiment_result.chance_to_win if experiment_result else {},
        "p_value": experiment_result.p_value if experiment_result else None,
        "significant": experiment_result.significant if experiment_result else None,
        "recommendation": experiment_result.recommendation if experiment_result else None,
        "note": experiment_result.note if experiment_result else "Experiment lookup not performed.",
    }

    if experiment_result is None or not experiment_result.available:
        note = experiment_result.note if experiment_result and experiment_result.note else "Experiment status unavailable."
        return CheckResult(
            name=CHECK_EXPERIMENT,
            status=CheckStatus.UNKNOWN,
            evidence=exp_evidence,
            explanation=(
                f"Experiment status/win probability is unavailable ({note}). "
                f"Falling back to retrieved multivariate configuration: {variants_evidence}."
            ),
            why_it_matters="Flagsmith returned no experiment metrics or winner; changing this multivariate flag could interrupt an untracked split or ship an unvalidated variant.",
            recommended_action="Verify manually whether an A/B test is still collecting data before altering weights or state.",
            human_review_required=True,
            critical=False,
        )

    if experiment_result.status == "RUNNING":
        override_note = (
            f" Proposed '{operation.value}' could override an active split."
            if operation in (OperationType.PREPARE_RELEASE, OperationType.PREPARE_ROLLBACK)
            else ""
        )
        return CheckResult(
            name=CHECK_EXPERIMENT,
            status=CheckStatus.WARN,
            evidence=exp_evidence,
            explanation=(
                f"Experiment is currently RUNNING (winner={experiment_result.winner}, "
                f"chance_to_win={experiment_result.chance_to_win}).{override_note}"
            ),
            why_it_matters="Modifying flag state or variant weights while an experiment is RUNNING can invalidate ongoing statistical results.",
            recommended_action="Wait for the experiment to conclude or explicitly confirm overriding the active split.",
            human_review_required=True,
            critical=False,
        )

    return CheckResult(
        name=CHECK_EXPERIMENT,
        status=CheckStatus.PASS,
        evidence=exp_evidence,
        explanation=(
            f"Experiment status is {experiment_result.status} "
            f"(winner={experiment_result.winner}, significant={experiment_result.significant})."
        ),
        why_it_matters="Experiment outcome is available from Flagsmith to inform the release decision.",
        recommended_action="Proceed using the observed experiment outcome.",
        human_review_required=False,
        critical=False,
    )


def check_release_context(
    release_context: list[str] | None,
    unmet_conditions: list[str] | None = None,
) -> CheckResult:
    """Optional check for user-supplied release conditions (SKIP when not provided)."""
    conditions = list(release_context or [])
    if not conditions:
        return CheckResult(
            name=CHECK_RELEASE_CONTEXT,
            status=CheckStatus.SKIP,
            evidence={"conditions": [], "unmet": []},
            explanation="No user-supplied release context provided.",
            why_it_matters="No external release freeze or QA conditions were supplied to constrain this release.",
            recommended_action="Optionally provide release conditions (e.g. freeze status or QA sign-off).",
            human_review_required=False,
            critical=False,
        )

    unmet = list(unmet_conditions or [])
    if unmet:
        return CheckResult(
            name=CHECK_RELEASE_CONTEXT,
            status=CheckStatus.WARN,
            evidence={"conditions": conditions, "unmet": unmet},
            explanation=f"Unmet release conditions reported: {', '.join(unmet)}.",
            why_it_matters="Unmet release conditions indicate a freeze, missing sign-off, or open release blocker.",
            recommended_action="Resolve or explicitly waive unmet release conditions before approving.",
            human_review_required=True,
            critical=False,
        )

    return CheckResult(
        name=CHECK_RELEASE_CONTEXT,
        status=CheckStatus.WARN,
        evidence={"conditions": conditions, "unmet": []},
        explanation=f"User-supplied release conditions recorded for human review: {', '.join(conditions)}.",
        why_it_matters="Explicit release conditions must be verified by a human before applying any change.",
        recommended_action="Confirm all recorded release conditions are satisfied before approving.",
        human_review_required=True,
        critical=False,
    )


def run_checks(
    flag_name: str,
    target_env: str,
    client: FlagsmithClient,
    project: str | int | None = None,
    source_env: str | None = None,
    operation: OperationType | None = None,
    release_context: list[str] | None = None,
    unmet_conditions: list[str] | None = None,
) -> list[CheckResult]:
    """Run deterministic checks, stopping immediately if Check 1 is a critical FAIL."""
    results: list[CheckResult] = []

    check1, target_state = check_flag_existence_and_state(
        flag_name=flag_name,
        target_env=target_env,
        client=client,
        project=project,
    )
    results.append(check1)

    if check1.status == CheckStatus.FAIL and check1.critical:
        return results

    assert target_state is not None

    source_state: FlagState | None = None
    if source_env and source_env.strip().lower() != target_state.environment.strip().lower():
        try:
            source_state = client.get_flag_state(flag_name, source_env, project=project)
        except FlagsmithError:
            source_state = None

    results.append(check_environment_parity(source_state, target_state, operation=operation))

    exp_result = client.get_experiment_results(
        feature_name=target_state.feature,
        environment_name=target_state.environment,
        project=project,
        feature_id=target_state.feature_id,
    )
    results.append(check_experiment_and_variants(target_state, exp_result, operation=operation))

    results.append(check_release_context(release_context, unmet_conditions=unmet_conditions))
    return results

