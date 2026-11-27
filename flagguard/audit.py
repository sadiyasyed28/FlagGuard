"""Audit JSON report writer with secret redaction, Release Safety Receipt, and Rich UI."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field
from rich.console import Console
from rich.markup import escape
from rich.panel import Panel
from rich.table import Table

from flagguard.approval import ApprovalRecord
from flagguard.checks import CheckResult, CheckStatus, sort_checks_by_severity
from flagguard.flagsmith_client import WriteExecutionResult, redact_secrets
from flagguard.parser import ParsedRequest
from flagguard.planner import ProposedAction, RollbackPlan
from flagguard.verdict import VerdictResult

_SEVERITY_LABELS: dict[CheckStatus, str] = {
    CheckStatus.FAIL: "CRITICAL (FAIL)",
    CheckStatus.WARN: "WARNINGS (WARN)",
    CheckStatus.UNKNOWN: "UNKNOWN / MISSING DATA",
    CheckStatus.SKIP: "SKIPPED",
    CheckStatus.PASS: "PASSED",
}


def group_findings_by_severity(checks: list[CheckResult]) -> dict[str, list[dict[str, Any]]]:
    """Group check findings by severity ordered from highest risk to lowest."""
    grouped: dict[str, list[dict[str, Any]]] = {}
    for chk in sort_checks_by_severity(checks):
        bucket = _SEVERITY_LABELS.get(chk.status, chk.status.value)
        grouped.setdefault(bucket, []).append(
            {
                "name": chk.name,
                "status": chk.status.value,
                "evidence": chk.evidence,
                "explanation": chk.explanation,
                "why_it_matters": chk.why_it_matters,
                "recommended_action": chk.recommended_action,
                "human_review_required": chk.human_review_required,
            }
        )
    return grouped


class ReleaseSafetyReceipt(BaseModel):
    receipt_ref: str
    flag: str
    environment: str
    observed_pre_action_state: dict[str, Any] | None = None
    verdict: str
    findings: list[dict[str, str]] = Field(default_factory=list)
    recommended_action: str
    approval_status: str
    executed_action: str
    read_back_verification: str
    rollback_info: str
    timestamp: str


def _extract_pre_action_state(report: AuditReport) -> dict[str, Any] | None:
    if report.execution and report.execution.previous_state is not None:
        st = report.execution.previous_state
        return {"enabled": st.enabled, "value": st.value, "type": st.type}
    if report.proposed_action and report.proposed_action.current_config:
        return dict(report.proposed_action.current_config)
    for chk in report.checks:
        if chk.status == CheckStatus.PASS and "enabled" in chk.evidence:
            return {
                "enabled": chk.evidence.get("enabled"),
                "value": chk.evidence.get("value"),
                "type": chk.evidence.get("type"),
            }
    return None


def build_release_receipt(
    report: AuditReport,
    report_path: Path | None = None,
) -> ReleaseSafetyReceipt:
    """Build a compact evidence-backed Release Safety Receipt from an AuditReport."""
    receipt_ref = report_path.name if report_path is not None else f"receipt_{report.timestamp}"
    flag = report.parsed.flag or "unavailable"
    env = report.parsed.target_environment or "unavailable"
    verdict_val = report.verdict.verdict.value if report.verdict else "CLARIFICATION_REQUIRED"

    findings = [
        {"name": c.name, "status": c.status.value, "explanation": c.explanation}
        for c in sort_checks_by_severity(report.checks)
    ]

    if report.proposed_action is not None:
        recommended = report.proposed_action.cli_command
    else:
        non_pass = [c for c in sort_checks_by_severity(report.checks) if c.status != CheckStatus.PASS]
        recommended = non_pass[0].recommended_action if non_pass else "No write proposed (read-only)."

    if report.approval is None:
        approval_status = "NOT_REQUESTED (read-only)"
    elif report.approval.granted:
        approval_status = f"GRANTED (typed={report.approval.typed_confirmation!r})"
    else:
        approval_status = f"REJECTED (typed={report.approval.typed_confirmation!r})"

    if report.execution is None or not report.execution.attempted:
        executed_action = "NONE"
        read_back = "NOT_APPLICABLE"
    else:
        executed_action = report.execution.operation or "EXECUTED"
        if report.execution.verified:
            read_back = "VERIFIED"
        else:
            err = f" ({report.execution.error})" if report.execution.error else ""
            read_back = f"FAILED{err}"

    if report.rollback_action is not None:
        rollback_info = report.rollback_action.rollback_operation
        if report.rollback_action.limitation:
            rollback_info += f" [Note: {report.rollback_action.limitation}]"
    else:
        rollback_info = "unavailable"

    return ReleaseSafetyReceipt(
        receipt_ref=receipt_ref,
        flag=flag,
        environment=env,
        observed_pre_action_state=_extract_pre_action_state(report),
        verdict=verdict_val,
        findings=findings,
        recommended_action=recommended,
        approval_status=approval_status,
        executed_action=executed_action,
        read_back_verification=read_back,
        rollback_info=rollback_info,
        timestamp=report.timestamp,
    )


class AuditReport(BaseModel):
    request: str
    parsed: ParsedRequest
    checks: list[CheckResult] = Field(default_factory=list)
    findings_by_severity: dict[str, list[dict[str, Any]]] = Field(default_factory=dict)
    verdict: VerdictResult | None = None
    proposed_action: ProposedAction | None = None
    rollback_action: RollbackPlan | None = None
    approval: ApprovalRecord | None = None
    execution: WriteExecutionResult | None = None
    receipt: ReleaseSafetyReceipt | None = None
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    metrics: dict[str, Any] = Field(default_factory=dict)

    def model_post_init(self, __context: Any) -> None:
        if self.checks and not self.findings_by_severity:
            self.findings_by_severity = group_findings_by_severity(self.checks)
        if self.receipt is None:
            self.receipt = build_release_receipt(self)


def sanitize_report_json(report: AuditReport, extra_secrets: list[str] | None = None) -> str:
    """Serialize an AuditReport to pretty JSON with all secrets redacted."""
    raw_json = report.model_dump_json(indent=2)
    return redact_secrets(raw_json, extra_secrets=extra_secrets)


def write_audit_report(
    report: AuditReport,
    reports_dir: Path | str = "reports",
    extra_secrets: list[str] | None = None,
) -> Path:
    """Write a redacted JSON audit report to reports/."""
    out_dir = Path(reports_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    flag_slug = report.parsed.flag or "unknown"
    out_path = out_dir / f"audit_{ts}_{flag_slug}.json"
    report.receipt = build_release_receipt(report, report_path=out_path)
    out_path.write_text(sanitize_report_json(report, extra_secrets=extra_secrets), encoding="utf-8")
    return out_path


def render_terminal_summary(console: Console, report: AuditReport, report_path: Path | None = None) -> None:
    """Render a concise, risk-prioritized Rich summary and compact Release Safety Receipt."""
    verdict_val = report.verdict.verdict.value if report.verdict else "CLARIFICATION_REQUIRED"
    verdict_color = {"READY": "green", "REVIEW REQUIRED": "yellow", "BLOCKED": "red"}.get(verdict_val, "cyan")

    verdict_lines = [f"[bold]Overall Verdict:[/bold] [{verdict_color}]{verdict_val}[/{verdict_color}]"]
    if report.verdict and report.verdict.reasons:
        for reason in report.verdict.reasons:
            verdict_lines.append(f"  - {escape(reason)}")
    console.print(Panel("\n".join(verdict_lines), title="FlagGuard Verdict", border_style=verdict_color))

    ordered = sort_checks_by_severity(report.checks)
    table = Table(title="Findings (Highest Risk First)", show_lines=True)
    table.add_column("Severity / Check", style="bold")
    table.add_column("Status")
    table.add_column("Explanation & Why It Matters")
    table.add_column("Next Action")
    table.add_column("Review?")

    for chk in ordered:
        color = {
            "PASS": "green",
            "WARN": "yellow",
            "FAIL": "red",
            "UNKNOWN": "cyan",
            "SKIP": "dim",
        }.get(chk.status.value, "white")
        details = escape(chk.explanation)
        if chk.why_it_matters:
            details += f"\n[dim]Why it matters:[/dim] {escape(chk.why_it_matters)}"
        review_str = "[yellow]Yes[/yellow]" if chk.human_review_required else "No"
        table.add_row(
            escape(chk.name),
            f"[{color}]{chk.status.value}[/{color}]",
            details,
            escape(chk.recommended_action),
            review_str,
        )

    console.print(table)

    receipt = build_release_receipt(report, report_path=report_path)
    pre_state_str = repr(receipt.observed_pre_action_state) if receipt.observed_pre_action_state else "unavailable"
    receipt_lines = [
        f"[bold]Receipt Ref:[/bold] {escape(receipt.receipt_ref)}",
        f"[bold]Flag / Env:[/bold] {escape(receipt.flag)} @ {escape(receipt.environment)}",
        f"[bold]Pre-Action State:[/bold] {escape(pre_state_str)}",
        f"[bold]Recommended:[/bold] {escape(receipt.recommended_action)}",
        f"[bold]Approval:[/bold] {escape(receipt.approval_status)}",
        f"[bold]Executed Action:[/bold] {escape(receipt.executed_action)}",
        f"[bold]Read-Back:[/bold] {escape(receipt.read_back_verification)}",
        f"[bold]Rollback:[/bold] {escape(receipt.rollback_info)}",
        f"[bold]Timestamp:[/bold] {escape(receipt.timestamp)}",
    ]
    if report_path is not None:
        receipt_lines.append(f"[bold]Audit JSON:[/bold] {escape(str(report_path))}")

    console.print(Panel("\n".join(receipt_lines), title="Release Safety Receipt", border_style=verdict_color))
