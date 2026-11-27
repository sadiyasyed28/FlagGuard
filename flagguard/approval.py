"""Human approval gate and verified write execution controller."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Callable

from pydantic import BaseModel
from rich.console import Console
from rich.panel import Panel

from flagguard.flagsmith_client import (
    FlagsmithClient,
    FlagsmithError,
    WriteExecutionResult,
    redact_secrets,
)
from flagguard.planner import ProposedAction, RollbackPlan


class ApprovalRecord(BaseModel):
    granted: bool
    typed_confirmation: str
    expected_confirmation: str
    flag: str
    environment: str
    operation: str
    timestamp: str
    reason: str


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def render_approval_prompt(
    console: Console,
    proposal: ProposedAction,
    rollback: RollbackPlan | None,
) -> None:
    """Display the exact operation, impact, and rollback before requesting typed confirmation."""
    lines = [
        f"[bold]Flag:[/bold] {proposal.flag}",
        f"[bold]Environment:[/bold] {proposal.environment}",
        f"[bold]Current config:[/bold] {proposal.current_config}",
        f"[bold]Proposed config:[/bold] {proposal.proposed_config}",
        f"[bold]Exact operation:[/bold] {proposal.cli_command}",
        f"[bold]Expected impact:[/bold] {proposal.expected_impact}",
        f"[bold]Rollback operation:[/bold] {rollback.rollback_operation if rollback else 'N/A'}",
    ]
    console.print(Panel("\n".join(lines), title="Human Approval Required", border_style="yellow"))


def request_approval(
    proposal: ProposedAction,
    rollback: RollbackPlan | None = None,
    input_fn: Callable[[str], str] | None = None,
    console: Console | None = None,
) -> ApprovalRecord:
    """Require the developer to type '<flag> <environment>' to approve; anything else cancels."""
    if console is not None:
        render_approval_prompt(console, proposal, rollback)

    expected = f"{proposal.flag} {proposal.environment}"
    prompt_text = f"Type '{expected}' to approve (anything else cancels): "
    reader = input_fn or input
    typed = reader(prompt_text).strip()
    parts = typed.split()

    granted = (
        len(parts) == 2
        and parts[0] == proposal.flag
        and parts[1].lower() == proposal.environment.lower()
    )
    reason = (
        "Exact flag and environment confirmation matched."
        if granted
        else f"Confirmation '{typed}' did not match required '{expected}'. Operation cancelled."
    )

    return ApprovalRecord(
        granted=granted,
        typed_confirmation=typed,
        expected_confirmation=expected,
        flag=proposal.flag,
        environment=proposal.environment,
        operation=proposal.cli_command,
        timestamp=_utc_now_iso(),
        reason=reason,
    )


def verify_approval(approval: ApprovalRecord | None, proposal: ProposedAction) -> bool:
    """Verify that an approval record exists, is granted, and matches the exact proposed action."""
    if approval is None or not approval.granted:
        return False
    return (
        approval.flag == proposal.flag
        and approval.environment.lower() == proposal.environment.lower()
        and approval.operation == proposal.cli_command
    )


def execute_approved_action(
    client: FlagsmithClient,
    proposal: ProposedAction,
    approval: ApprovalRecord | None,
    project: str | int | None = None,
) -> WriteExecutionResult:
    """Execute only an explicitly approved operation, without automatic retries, and verify via read-back."""
    if not verify_approval(approval, proposal):
        return WriteExecutionResult(
            attempted=False,
            success=False,
            verified=False,
            operation=proposal.cli_command,
            flag=proposal.flag,
            environment=proposal.environment,
            error="Write blocked: valid human approval matching the exact proposed action is required.",
        )

    try:
        previous_state = client.get_flag_state(proposal.flag, proposal.environment, project=project)
    except FlagsmithError as exc:
        return WriteExecutionResult(
            attempted=False,
            success=False,
            verified=False,
            operation=proposal.cli_command,
            flag=proposal.flag,
            environment=proposal.environment,
            error=f"Aborted write because previous state could not be retrieved: {redact_secrets(str(exc))}",
        )

    try:
        if proposal.action_type == "enable":
            cli_out = client.enable_flag(proposal.flag, proposal.environment, project=project)
            expected_enabled = True
        elif proposal.action_type == "disable":
            cli_out = client.disable_flag(proposal.flag, proposal.environment, project=project)
            expected_enabled = False
        else:
            return WriteExecutionResult(
                attempted=False,
                success=False,
                verified=False,
                operation=proposal.cli_command,
                flag=proposal.flag,
                environment=proposal.environment,
                previous_state=previous_state,
                error=f"Unsupported action_type '{proposal.action_type}'.",
            )
    except FlagsmithError as exc:
        return WriteExecutionResult(
            attempted=True,
            success=False,
            verified=False,
            operation=proposal.cli_command,
            flag=proposal.flag,
            environment=proposal.environment,
            previous_state=previous_state,
            error=f"Write failed (no automatic retry): {redact_secrets(str(exc))}",
        )

    try:
        post_state = client.get_flag_state(proposal.flag, proposal.environment, project=project)
    except FlagsmithError as exc:
        return WriteExecutionResult(
            attempted=True,
            success=False,
            verified=False,
            operation=proposal.cli_command,
            flag=proposal.flag,
            environment=proposal.environment,
            previous_state=previous_state,
            cli_output=redact_secrets(cli_out),
            error=f"Write ran but read-back verification failed: {redact_secrets(str(exc))}",
        )

    verified = post_state.enabled is expected_enabled
    return WriteExecutionResult(
        attempted=True,
        success=verified,
        verified=verified,
        operation=proposal.cli_command,
        flag=proposal.flag,
        environment=proposal.environment,
        previous_state=previous_state,
        post_write_state=post_state,
        cli_output=redact_secrets(cli_out),
        error=None if verified else f"Read-back enabled={post_state.enabled} did not match expected={expected_enabled}.",
    )

