"""Evidence-backed rollout and rollback planner for FlagGuard."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from flagguard.checks import CheckResult, CheckStatus
from flagguard.flagsmith_client import FlagState
from flagguard.parser import OperationType, ParsedRequest


class ProposedAction(BaseModel):
    flag: str
    environment: str
    action_type: str  # "enable" | "disable" | "update"
    current_config: dict[str, Any] = Field(default_factory=dict)
    proposed_config: dict[str, Any] = Field(default_factory=dict)
    cli_command: str
    expected_impact: str


class RolloutPlan(BaseModel):
    flag: str
    environment: str
    current_config: dict[str, Any] = Field(default_factory=dict)
    proposed_config: dict[str, Any] = Field(default_factory=dict)
    operation: str
    what_to_monitor: list[str] = Field(default_factory=list)
    condition_to_proceed: str


class RollbackPlan(BaseModel):
    flag: str
    environment: str
    previous_config: dict[str, Any] = Field(default_factory=dict)
    rollback_operation: str
    expected_effect: str
    limitation: str | None = None
    verified_previous_state: bool = True


def _snapshot(state: FlagState) -> dict[str, Any]:
    return {
        "enabled": state.enabled,
        "value": state.value,
        "type": state.type,
        "variants": [{"key": v.key, "value": v.value, "weight": v.weight} for v in state.variants],
    }


def build_plans(
    parsed: ParsedRequest,
    target_state: FlagState | None,
    source_state: FlagState | None = None,
    checks: list[CheckResult] | None = None,
    project: str | int | None = None,
) -> tuple[ProposedAction | None, RolloutPlan | None, RollbackPlan | None]:
    """Build rollout and rollback plans strictly from retrieved Flagsmith state and user input."""
    if parsed.operation in (OperationType.AUDIT, OperationType.COMPARE):
        return None, None, None

    if target_state is None:
        return None, None, None

    proj_arg = f" -p {project}" if project is not None else ""
    current_cfg = _snapshot(target_state)
    verified_prev = target_state.enabled is not None

    if parsed.operation == OperationType.PREPARE_ROLLBACK:
        cli_cmd = (
            f"flagsmith flag disable {target_state.feature}{proj_arg} "
            f"-e <ENV_KEY:{target_state.environment}> --yes --json"
        )
        proposed_cfg = {**current_cfg, "enabled": False}
        proposal = ProposedAction(
            flag=target_state.feature,
            environment=target_state.environment,
            action_type="disable",
            current_config=current_cfg,
            proposed_config=proposed_cfg,
            cli_command=cli_cmd,
            expected_impact=f"Disables '{target_state.feature}' in '{target_state.environment}'.",
        )
        rollout = RolloutPlan(
            flag=target_state.feature,
            environment=target_state.environment,
            current_config=current_cfg,
            proposed_config=proposed_cfg,
            operation=cli_cmd,
            what_to_monitor=[
                f"Flag '{target_state.feature}' enabled=false in '{target_state.environment}' via read-back.",
                "Application behavior for the disabled feature.",
            ],
            condition_to_proceed="Explicit human approval typing flag and environment.",
        )
        restore_flag = "--enable" if target_state.enabled else "--disable"
        rollback_cmd = (
            f"flagsmith flag update {target_state.feature}{proj_arg} "
            f"-e <ENV_KEY:{target_state.environment}> {restore_flag} --yes --json"
        )
        limitation = (
            None
            if verified_prev
            else "Previous state could not be retrieved reliably; rollback is not fully verified."
        )
        rollback = RollbackPlan(
            flag=target_state.feature,
            environment=target_state.environment,
            previous_config=current_cfg,
            rollback_operation=rollback_cmd,
            expected_effect=f"Restores '{target_state.feature}' in '{target_state.environment}' to enabled={target_state.enabled}.",
            limitation=limitation,
            verified_previous_state=verified_prev,
        )
        return proposal, rollout, rollback

    # PREPARE_RELEASE
    if target_state.enabled:
        action_type = "enable"
        cli_cmd = (
            f"flagsmith flag enable {target_state.feature}{proj_arg} "
            f"-e <ENV_KEY:{target_state.environment}> --yes --json"
        )
    else:
        action_type = "enable"
        cli_cmd = (
            f"flagsmith flag enable {target_state.feature}{proj_arg} "
            f"-e <ENV_KEY:{target_state.environment}> --yes --json"
        )

    proposed_cfg = {**current_cfg, "enabled": True}
    monitor_items = [
        f"Flag '{target_state.feature}' enabled state and value in '{target_state.environment}' via Flagsmith read-back."
    ]
    if target_state.variants:
        weights_str = ", ".join(f"{v.key}={v.weight}%" for v in target_state.variants)
        monitor_items.append(f"Retrieved multivariate variant weights in '{target_state.environment}': {weights_str}.")
    if source_state is not None:
        monitor_items.append(
            f"Comparison source '{source_state.environment}' state: enabled={source_state.enabled}, value={source_state.value!r}."
        )
    if parsed.release_context:
        monitor_items.append(f"User-supplied release conditions: {', '.join(parsed.release_context)}.")

    has_warn_or_unknown = any(
        c.status in (CheckStatus.WARN, CheckStatus.UNKNOWN) for c in (checks or [])
    )
    condition = (
        "Resolve or explicitly accept REVIEW REQUIRED findings, then provide typed human approval."
        if has_warn_or_unknown
        else "Provide typed human approval."
    )

    proposal = ProposedAction(
        flag=target_state.feature,
        environment=target_state.environment,
        action_type=action_type,
        current_config=current_cfg,
        proposed_config=proposed_cfg,
        cli_command=cli_cmd,
        expected_impact=(
            f"Enables '{target_state.feature}' in '{target_state.environment}' "
            f"(previously enabled={target_state.enabled})."
        ),
    )
    rollout = RolloutPlan(
        flag=target_state.feature,
        environment=target_state.environment,
        current_config=current_cfg,
        proposed_config=proposed_cfg,
        operation=cli_cmd,
        what_to_monitor=monitor_items,
        condition_to_proceed=condition,
    )

    rollback_cmd = (
        f"flagsmith flag disable {target_state.feature}{proj_arg} "
        f"-e <ENV_KEY:{target_state.environment}> --yes --json"
    )
    limitation = (
        None
        if verified_prev
        else "Previous state could not be retrieved reliably; rollback is not fully verified."
    )
    if target_state.enabled is True and limitation is None:
        limitation = "Flag was already enabled prior to this operation; disabling will turn it off completely."

    rollback = RollbackPlan(
        flag=target_state.feature,
        environment=target_state.environment,
        previous_config=current_cfg,
        rollback_operation=rollback_cmd,
        expected_effect=f"Disables '{target_state.feature}' in '{target_state.environment}' if release issues occur.",
        limitation=limitation,
        verified_previous_state=verified_prev,
    )
    return proposal, rollout, rollback

