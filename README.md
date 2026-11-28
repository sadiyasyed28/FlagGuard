<div align="center">

# 🛡️ FlagGuard

### Ship feature flags with confidence.

A release-safety agent for **Flagsmith** that checks rollout risk, explains the evidence, and prepares a safe plan — with a human in control of every write.

[![CI](https://github.com/sadiyasyed28/FlagGuard/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/sadiyasyed28/FlagGuard/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-7867C5?logo=python&logoColor=white)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-DF8DB7)](LICENSE)

**[⚔️ Open the FlagGuard Live Demo](https://flagguard-blzi.onrender.com)**

<sub>Browser demo uses simulated fixtures · Read-only · No live Flagsmith calls or flag changes</sub>

</div>

---

## The release gate

`Request → Inspect → Evaluate → Verdict → Plan`

| Verdict | What it means |
|:--|:--|
| 🟢 **READY** | Required checks pass with available evidence. |
| 🟡 **REVIEW REQUIRED** | Something is uncertain or needs human review. |
| 🔴 **BLOCKED** | A critical check failed. Stop and investigate. |

FlagGuard's verdicts come from **deterministic Python checks**, not an LLM-generated safety score.

## Built for safer releases

- **Evidence-first checks** — flag existence, environment parity, experiment awareness, and optional release context.
- **Actionable plans** — proposed rollout and rollback steps grounded in the observed state.
- **Human approval** — writes are opt-in and require exact flag + environment confirmation.
- **Verify, don't assume** — read-back checks confirm the resulting state; failed writes are not automatically retried.
- **Safe receipts** — structured reports with secret redaction and a clear action status.

## Flagsmith + agent skills

**Track 2 · AI Agents & Feature Flags**  
FlagGuard turns a release request into targeted Flagsmith reads, risk checks, evidence, and release guidance.

**Track 4 · Flagsmith Agent Skills**  
The reusable [Release Safety Skill](skills/flagguard-release-safety/SKILL.md) guides compatible coding agents through the same safety-first workflow.

> The real CLI workflow reads an authenticated Flagsmith project. The public website is a separate fixture-based demo; it never touches a live account.

## Quick start

Requires Python 3.11+ and the [Flagsmith CLI](https://docs.flagsmith.com/clients/cli).

```powershell
git clone https://github.com/sadiyasyed28/FlagGuard.git
cd FlagGuard
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev,web]"
```

Authenticate with Flagsmith, then try a read-only request:

```powershell
flagsmith login
flagguard "Prepare checkout_v2_3 for production"
```

Writes are never part of the default run. For the approved-write flow and judge-ready commands, see the [Judge Walkthrough](docs/judge_walkthrough.md).

## Under the hood

| Component | Role |
|---|---|
| Python + Pydantic | Request parsing and deterministic verdicts |
| Flagsmith CLI / API fallback | Read flag and environment state |
| FastAPI | Safe, fixture-based browser demo |
| Release Safety Receipt | Evidence, verdict, and redacted action record |
| Agent Skill | Repeatable workflow for coding agents |

## Proof & project notes

- [Sample safety receipt](examples/sample_receipt.md)
- [Benchmark methodology](docs/benchmark_methodology.md)
- [Filtered vs. unfiltered context](examples/filtered_vs_unfiltered.md)
- [Verified Flagsmith command matrix](docs/verified_command_matrix.md)

**Measured impact:** 5 manual commands → 1 FlagGuard command in the scripted comparison. The three-trial benchmark is small, and its runtime was slower than the scripted baseline; context reduction is a character-based token estimate, not hosted-model billing. See the methodology before interpreting the numbers.

## Tests

Latest recorded local suite: **48 passed**. CI runs the offline test suite on Python 3.11–3.14 without Flagsmith credentials or live writes.

```powershell
python -m pytest -v
```

---

<div align="center">

**Toggle Wars · WeMakeDevs × Flagsmith**

[Live Demo](https://flagguard-blzi.onrender.com) · [Judge Walkthrough](docs/judge_walkthrough.md) · [Agent Skill](skills/flagguard-release-safety/SKILL.md)

</div>
