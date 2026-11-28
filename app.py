"""FastAPI entry point for FlagGuard's safe interactive web demo."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from flagguard.agent import run_agent
from flagguard.audit import AuditReport
from flagguard.checks import sort_checks_by_severity
from flagguard.demo_client import DemoFlagsmithClient
from flagguard.flagsmith_client import FlagsmithError
from flagguard.parser import EXAMPLE_REQUESTS

app = FastAPI(
    title="FlagGuard Demo",
    description="Simulated read-only release-safety walkthrough.",
    version="1.0.0",
)
PUBLIC_INDEX = Path(__file__).parent / "public" / "index.html"


class DemoRunRequest(BaseModel):
    request: str = Field(min_length=1, max_length=300)
    scenario: str = Field(default="review", pattern="^(ready|review|blocked)$")
    release_context: list[str] = Field(default_factory=list, max_length=5)


@app.get("/api/health")
def health():
    return {"status": "ok", "mode": "simulated-read-only-demo"}


@app.post("/api/demo/run")
def run_demo(payload: DemoRunRequest):
    cleaned_request = payload.request.strip()
    if not cleaned_request:
        raise HTTPException(status_code=422, detail="Request cannot be empty.")

    client = DemoFlagsmithClient(scenario=payload.scenario)
    try:
        result = run_agent(
            raw_request=cleaned_request,
            client=client,
            project=client.PROJECT_LABEL,
            release_context=payload.release_context,
        )
    except FlagsmithError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    ordered_checks = sort_checks_by_severity(result.checks)
    report = AuditReport(
        request=cleaned_request,
        parsed=result.parsed,
        checks=ordered_checks,
        verdict=result.verdict,
        proposed_action=result.proposed_action,
        rollback_action=result.rollback_plan,
        metrics={
            "demo_mode": "SIMULATED",
            "external_flagsmith_calls": 0,
            "writes_allowed": False,
        },
    )
    return {
        "mode": "SIMULATED",
        "project": client.PROJECT_LABEL,
        "scenario": payload.scenario,
        "needs_clarification": result.needs_clarification,
        "clarification_question": result.clarification_question,
        "suggested_requests": list(EXAMPLE_REQUESTS) if result.needs_clarification else [],
        "parsed": result.parsed.model_dump(mode="json"),
        "checks": [c.model_dump(mode="json") for c in ordered_checks],
        "verdict": result.verdict.model_dump(mode="json") if result.verdict else None,
        "proposal": result.proposed_action.model_dump(mode="json") if result.proposed_action else None,
        "rollout": result.rollout_plan.model_dump(mode="json") if result.rollout_plan else None,
        "rollback": result.rollback_plan.model_dump(mode="json") if result.rollback_plan else None,
        "receipt": report.receipt.model_dump(mode="json") if report.receipt else None,
        "safety": {
            "external_flagsmith_calls": 0,
            "writes_allowed": False,
            "fixture_data_only": True,
        },
    }


@app.get("/", include_in_schema=False)
def homepage():
    return FileResponse(PUBLIC_INDEX)
