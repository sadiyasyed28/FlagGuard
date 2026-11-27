"""Audit JSON report writer with secret redaction and Rich terminal summary."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field
from rich.console import Console
from rich.markup import escape
from rich.panel import Panel
from rich.table import Table

from flagguard.approval import ApprovalRecord
from flagguard.checks import CheckResult
from flagguard.flagsmith_client import WriteExecutionResult, redact_secrets
from flagguard.parser import ParsedRequest
from flagguard.planner import ProposedAction, RollbackPlan
from flagguard.verdict import VerdictResult


class AuditReport(BaseModel):
    request: str
    parsed: ParsedRequest
    checks: list[CheckResult] = Field(default_factory=list)
    verdict: VerdictResult | None = None
    proposed_action: ProposedAction | None = None
    rollback_action: RollbackPlan | None = None
    approval: ApprovalRecord | None = None
    execution: WriteExecutionResult | None = None
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    metrics: dict[str, Any] = Field(default_factory=dict)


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
    """Render a concise Rich summary of checks, verdict, approval, and execution."""
    table = Table(title="FlagGuard Checks", show_lines=True)
    table.add_column("Check", style="bold")
    table.add_column("Status")
    table.add_column("Explanation")

    for chk in report.checks:
        color = {
            "PASS": "green",
            "WARN": "yellow",
            "FAIL": "red",
            "UNKNOWN": "cyan",
            "SKIP": "dim",
        }.get(chk.status.value, "white")
        table.add_row(chk.name, f"[{color}]{chk.status.value}[/{color}]", escape(chk.explanation))

    console.print(table)

    verdict_val = report.verdict.verdict.value if report.verdict else "CLARIFICATION_REQUIRED"
    verdict_color = {"READY": "green", "REVIEW REQUIRED": "yellow", "BLOCKED": "red"}.get(verdict_val, "cyan")
    lines = [f"[bold]Verdict:[/bold] [{verdict_color}]{verdict_val}[/{verdict_color}]"]

    if report.approval is not None:
        lines.append(
            f"[bold]Approval:[/bold] {'GRANTED' if report.approval.granted else 'REJECTED'} "
            f"(typed={report.approval.typed_confirmation!r})"
        )
    if report.execution is not None:
        lines.append(
            f"[bold]Execution:[/bold] attempted={report.execution.attempted}, "
            f"success={report.execution.success}, verified={report.execution.verified}"
        )
        if report.execution.error:
            lines.append(f"[bold red]Execution error:[/bold red] {report.execution.error}")
    if report_path is not None:
        lines.append(f"[bold]Audit report:[/bold] {report_path}")

    console.print(Panel("\n".join(lines), title="FlagGuard Summary", border_style=verdict_color))

