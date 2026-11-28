"""Controlled tool-calling workflow agent for FlagGuard."""

from __future__ import annotations

from pydantic import BaseModel, Field

from flagguard.checks import (
    CheckResult,
    CheckStatus,
    check_environment_parity,
    check_experiment_and_variants,
    check_flag_existence_and_state,
    check_release_context,
)
from flagguard.flagsmith_client import FlagsmithClient, FlagsmithError, FlagState
from flagguard.parser import OperationType, ParsedRequest, parse_request
from flagguard.planner import ProposedAction, RollbackPlan, RolloutPlan, build_plans
from flagguard.verdict import Verdict, VerdictResult, compute_verdict


class AgentResult(BaseModel):
    parsed: ParsedRequest
    target_state: FlagState | None = None
    source_state: FlagState | None = None
    checks: list[CheckResult] = Field(default_factory=list)
    verdict: VerdictResult | None = None
    proposed_action: ProposedAction | None = None
    rollout_plan: RolloutPlan | None = None
    rollback_plan: RollbackPlan | None = None
    needs_clarification: bool = False
    clarification_question: str | None = None
    tool_calls: list[str] = Field(default_factory=list)


def run_agent(
    raw_request: str,
    client: FlagsmithClient,
    project: str | int | None = None,
    release_context: list[str] | None = None,
    unmet_conditions: list[str] | None = None,
) -> AgentResult:
    """Execute the controlled FlagGuard read/check/verdict/plan workflow.

    Never generates or overrides the verdict, and never treats a request as write permission.
    """
    parsed = parse_request(raw_request, release_context=release_context)
    if parsed.needs_clarification:
        return AgentResult(
            parsed=parsed,
            needs_clarification=True,
            clarification_question=parsed.clarification_question,
            tool_calls=[],
        )

    assert parsed.flag is not None
    assert parsed.target_environment is not None

    tool_calls: list[str] = [f"get_flag_state:{parsed.flag}@{parsed.target_environment}"]
    check1, target_state = check_flag_existence_and_state(
        flag_name=parsed.flag,
        target_env=parsed.target_environment,
        client=client,
        project=project,
    )
    checks: list[CheckResult] = [check1]

    if check1.status == CheckStatus.FAIL and check1.critical:
        verdict = compute_verdict(checks, operation=parsed.operation)
        return AgentResult(
            parsed=parsed,
            target_state=None,
            source_state=None,
            checks=checks,
            verdict=verdict,
            tool_calls=tool_calls,
        )

    assert target_state is not None

    source_state: FlagState | None = None
    source_error: str | None = None
    needs_source = parsed.operation in (OperationType.PREPARE_RELEASE, OperationType.COMPARE)
    if (
        needs_source
        and parsed.source_environment
        and parsed.source_environment.lower() != target_state.environment.lower()
    ):
        tool_calls.append(f"get_flag_state:{parsed.flag}@{parsed.source_environment}")
        try:
            source_state = client.get_flag_state(parsed.flag, parsed.source_environment, project=project)
        except FlagsmithError as exc:
            source_state = None
            source_error = str(exc)

    checks.append(
        check_environment_parity(
            source_state,
            target_state,
            operation=parsed.operation,
            source_error=source_error,
        )
    )

    tool_calls.append(f"get_experiment_results:{target_state.feature}@{target_state.environment}")
    exp_result = client.get_experiment_results(
        feature_name=target_state.feature,
        environment_name=target_state.environment,
        project=project,
        feature_id=target_state.feature_id,
    )
    checks.append(check_experiment_and_variants(target_state, exp_result, operation=parsed.operation))
    checks.append(check_release_context(parsed.release_context, unmet_conditions=unmet_conditions))

    verdict = compute_verdict(checks, operation=parsed.operation)

    proposal: ProposedAction | None = None
    rollout: RolloutPlan | None = None
    rollback: RollbackPlan | None = None
    if verdict.verdict != Verdict.BLOCKED:
        proposal, rollout, rollback = build_plans(
            parsed=parsed,
            target_state=target_state,
            source_state=source_state,
            checks=checks,
            project=project,
        )

    return AgentResult(
        parsed=parsed,
        target_state=target_state,
        source_state=source_state,
        checks=checks,
        verdict=verdict,
        proposed_action=proposal,
        rollout_plan=rollout,
        rollback_plan=rollback,
        tool_calls=tool_calls,
    )

