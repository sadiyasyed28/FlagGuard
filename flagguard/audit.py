"""Audit JSON report writer with secret redaction and Rich terminal summary."""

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
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    metrics: dict[str, Any] = Field(default_factory=dict)

    def model_post_init(self, __context: Any) -> None:
        if self.checks and not self.findings_by_severity:
            self.findings_by_severity = group_findings_by_severity(self.checks)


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
    out_path.write_text(sanitize_report_json(report, extra_secrets=extra_secrets), encoding="utf-8")
    return out_path


def render_terminal_summary(console: Console, report: AuditReport, report_path: Path | None = None) -> None:
    """Render a concise, risk-prioritized Rich summary of verdict, findings, and next actions."""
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

    summary_lines: list[str] = []
    if report.approval is not None:
        summary_lines.append(
            f"[bold]Approval:[/bold] {'GRANTED' if report.approval.granted else 'REJECTED'} "
            f"(typed={escape(repr(report.approval.typed_confirmation))})"
        )
    if report.execution is not None:
        summary_lines.append(
            f"[bold]Execution:[/bold] attempted={report.execution.attempted}, "
            f"success={report.execution.success}, verified={report.execution.verified}"
        )
        if report.execution.error:
            summary_lines.append(f"[bold red]Execution error:[/bold red] {escape(report.execution.error)}")
    if report_path is not None:
        summary_lines.append(f"[bold]Audit report:[/bold] {escape(str(report_path))}")

    if summary_lines:
        console.print(Panel("\n".join(summary_lines), title="Execution & Audit", border_style=verdict_color))
