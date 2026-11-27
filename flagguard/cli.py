"""Python CLI entry point for FlagGuard."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from rich.console import Console
from rich.panel import Panel

from flagguard.agent import run_agent
from flagguard.approval import execute_approved_action, request_approval
from flagguard.audit import (
    AuditReport,
    render_terminal_summary,
    sanitize_report_json,
    write_audit_report,
)
from flagguard.flagsmith_client import FlagsmithClient, FlagsmithError, WriteExecutionResult
from flagguard.verdict import Verdict


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="flagguard",
        description="FlagGuard — Release-safety agent for Flagsmith",
    )
    parser.add_argument("request", nargs="?", help="Plain-English release request.")
    parser.add_argument("--file", "-f", help="Read the release request from a text file.")
    parser.add_argument(
        "--project",
        "-p",
        default=os.getenv("FLAGSMITH_PROJECT", "FlagGuard Demo"),
        help="Flagsmith project ID or name (default: FLAGSMITH_PROJECT or 'FlagGuard Demo').",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Prompt for explicit human approval and execute the proposed write if granted.",
    )
    parser.add_argument(
        "--release-context",
        action="append",
        default=[],
        help="Optional release condition (repeatable).",
    )
    parser.add_argument(
        "--reports-dir",
        default="reports",
        help="Directory for JSON audit reports (default: reports).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="json_output",
        help="Print the sanitized JSON audit report to stdout.",
    )
    return parser


def main(argv: list[str] | None = None, client: FlagsmithClient | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    console = Console()

    raw_request = args.request
    if not raw_request and args.file:
        raw_request = Path(args.file).read_text(encoding="utf-8").strip()
    if not raw_request:
        console.print("[red]Error:[/red] Provide a release request string or --file <path>.")
        return 2

    active_client = client or FlagsmithClient(
        project=args.project,
        env_aliases={"staging": "development"},
    )

    try:
        result = run_agent(
            raw_request=raw_request,
            client=active_client,
            project=args.project,
            release_context=args.release_context,
        )
    except FlagsmithError as exc:
        console.print(f"[red]Flagsmith error:[/red] {exc}")
        return 1

    if result.needs_clarification:
        console.print(Panel(result.clarification_question or "Clarification needed.", title="Clarification Required"))
        return 2

    approval_record = None
    execution_result = WriteExecutionResult(attempted=False, success=False, verified=False)

    if (
        args.apply
        and result.proposed_action is not None
        and result.verdict is not None
        and result.verdict.verdict != Verdict.BLOCKED
    ):
        approval_record = request_approval(
            proposal=result.proposed_action,
            rollback=result.rollback_plan,
            console=console,
        )
        if approval_record.granted:
            execution_result = execute_approved_action(
                client=active_client,
                proposal=result.proposed_action,
                approval=approval_record,
                project=args.project,
            )

    report = AuditReport(
        request=raw_request,
        parsed=result.parsed,
        checks=result.checks,
        verdict=result.verdict,
        proposed_action=result.proposed_action,
        rollback_action=result.rollback_plan,
        approval=approval_record,
        execution=execution_result,
        metrics={"tool_calls_count": len(result.tool_calls), "tool_calls": result.tool_calls},
    )

    report_path = write_audit_report(report, reports_dir=args.reports_dir)

    if args.json_output:
        print(sanitize_report_json(report))
    else:
        render_terminal_summary(console, report, report_path=report_path)

    if result.verdict and result.verdict.verdict == Verdict.BLOCKED:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

