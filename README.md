<div align="center">

# 🛡️ FlagGuard

### Ship feature flags with confidence.

A release-safety agent for **Flagsmith**. FlagGuard inspects the state behind a release request, explains the evidence, and prepares rollout and rollback guidance — while keeping every write under human control.

[![CI](https://github.com/sadiyasyed28/FlagGuard/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/sadiyasyed28/FlagGuard/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-7867C5?logo=python&logoColor=white)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-DF8DB7)](LICENSE)

**[⚔️ Open the FlagGuard Live Demo](https://flagguard-blzi.onrender.com)**

<sub>Browser demo uses simulated fixtures · Read-only · No live Flagsmith calls or flag changes</sub>

</div>

---

## Why FlagGuard?

Feature flags make gradual releases possible — but a flag being present doesn't automatically mean a release is safe. Teams still need to compare environments, understand experiment state, spot missing evidence, and prepare a rollback before changing production.

FlagGuard turns that investigation into one repeatable workflow. Instead of manually stitching together several CLI/API commands and interpreting the output yourself, you get a structured safety assessment with the evidence and next steps in one place.

## The release gate

`Request → Inspect → Evaluate → Verdict → Plan`

| Verdict | Meaning | Next step |
|:--|:--|:--|
| 🟢 **READY** | Required checks pass with the available evidence. | Review the plan before release. |
| 🟡 **REVIEW REQUIRED** | A warning, mismatch, or unknown result needs human judgment. | Inspect the finding; don't treat uncertainty as a pass. |
| 🔴 **BLOCKED** | A critical check failed. | Stop and resolve the failure before proceeding. |

**The verdict is deterministic.** Python checks and explicit rules decide the result; an LLM does not invent a safety score or override a failed check.

## What happens during a run?

1. **Understand the request** — parse the flag, target environment, and operation. Ambiguous requests ask for clarification before calling tools.
2. **Read the relevant state** — retrieve the flag and environment information from the selected Flagsmith project.
3. **Run focused checks** — inspect existence, environment parity, experiment/variant awareness, and optional release context.
4. **Explain the result** — show each check's status and why it matters. Critical failures stop the workflow early.
5. **Prepare the next move** — generate an evidence-backed rollout proposal and rollback plan, then write a redacted safety receipt.

## Built around release safety

- **Evidence-first checks** — findings are tied to retrieved state, not assumptions.
- **Unknown stays unknown** — missing experiment data is surfaced as uncertainty, never silently converted into READY.
- **Actionable plans** — proposed changes include current/proposed configuration, expected impact, and rollback guidance.
- **Human approval** — writes are opt-in and require an exact `<flag> <environment>` confirmation.
- **No blind retries** — a failed write is not automatically repeated.
- **Read-back verification** — after an approved write, FlagGuard retrieves the state again and checks whether it matches the expected result.
- **Safe receipts** — structured audit output records the decision and action status with secret redaction.

## Demo video

Watch the short walkthrough of FlagGuard:

**[▶ Watch the FlagGuard demo on YouTube](https://youtube.com/shorts/wTDoRSlSG04)**

## See it in action

The public website is the fastest way to explore the experience:

**[Launch the FlagGuard Live Demo →](https://flagguard-blzi.onrender.com)**

Choose a simulated scenario, submit a release request, and inspect the verdict, check explanations, plan, and receipt. The browser demo is intentionally isolated from real Flagsmith accounts: it uses fixtures, makes zero external Flagsmith requests, and cannot change flags.

For the **real integration**, use the CLI with a Flagsmith project you own. The [Judge Walkthrough](docs/judge_walkthrough.md) shows the authenticated, read-only path and the optional approval flow in a disposable environment.

## Flagsmith + agent skills

**Track 2 · AI Agents & Feature Flags**  
FlagGuard connects an agent-style release request to targeted Flagsmith reads, deterministic risk checks, and a practical release decision.

**Track 4 · Flagsmith Agent Skills**  
The reusable [Release Safety Skill](.agents/skills/flagguard-release-safety/SKILL.md) is placed in the project-level agent skills directory so compatible agents can discover it. The [full workflow and verified command matrix](skills/flagguard-release-safety/SKILL.md) remain available in the repository.

To use it, open FlagGuard in a compatible coding agent and ask it to audit a flag, compare environments, or prepare a rollout. The skill directs the agent to read first, explain evidence, require exact human approval before writes, and verify approved changes afterward.

## Quick start

Requires **Python 3.11+** and the [Flagsmith CLI](https://docs.flagsmith.com/clients/cli).

### 1. Install

```powershell
git clone https://github.com/sadiyasyed28/FlagGuard.git
cd FlagGuard
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev,web]"
```

### 2. Authenticate with Flagsmith

```powershell
flagsmith login
flagsmith auth status
```

Use a project you own or a disposable demo project. Keep API keys out of terminal recordings and source control.

### 3. Run a read-only release check

```powershell
flagguard "Prepare checkout_v2_3 for production" --project <your-project-id>
```

The default run is read-only. It evaluates the request, prints the verdict and plans, and writes a sanitized audit report under `reports/`.

### 4. Explore the approved-write path

Do not use production for a write demonstration. Follow the [Judge Walkthrough](docs/judge_walkthrough.md) and use a disposable flag in a project you control. FlagGuard displays the exact operation and rollback, requires typed approval, attempts the write once, and performs read-back verification.

## Architecture at a glance

| Layer | Responsibility |
|---|---|
| Request parser | Converts natural-language requests into a validated operation; asks for clarification when required. |
| Flagsmith client | Uses the CLI first, with a verified Admin API fallback for supported reads. |
| Deterministic checks | Evaluates flag existence/state, environment parity, experiment awareness, and optional release context. |
| Verdict engine | Maps check outcomes to READY, REVIEW REQUIRED, or BLOCKED using explicit rules. |
| Planner + approval gate | Builds rollout/rollback proposals and prevents unapproved writes. |
| Audit receipt | Produces a structured, redacted record of findings and execution verification. |
| FastAPI demo | Serves a fixture-backed browser experience that is isolated from live Flagsmith. |

## Evidence & reproducibility

- [Judge walkthrough — real CLI path](docs/judge_walkthrough.md)
- [Verified Flagsmith command matrix](docs/verified_command_matrix.md)
- [Sample safety receipt](examples/sample_receipt.md)
- [Filtered vs. unfiltered context](examples/filtered_vs_unfiltered.md)
- [Benchmark methodology](docs/benchmark_methodology.md)

### What the benchmark says — and doesn't say

In a three-trial, read-only comparison of the same task, the manual baseline used **5 CLI commands** and FlagGuard used **1**. That is a reduction in command count for the scripted workflow, not proof of faster end-to-end human work.

The recorded FlagGuard runtime was slower than the scripted baseline. The context comparison is a **character-based token estimate**; FlagGuard's deterministic CLI path does not call a hosted LLM, so the project does not claim measured model-token or API-cost savings. See the methodology and raw results before drawing conclusions.

## Run the tests

The offline test suite uses mocks and fixtures; it does not require Flagsmith credentials or perform live writes.

```powershell
python -m pytest -v
```

The latest repository validation recorded **48 passing tests**. GitHub Actions is configured for Python 3.11, 3.12, 3.13, and 3.14.

## Project

Built for **Toggle Wars · WeMakeDevs × Flagsmith**.

<div align="center">

[Live Demo](https://flagguard-blzi.onrender.com) · [Judge Walkthrough](docs/judge_walkthrough.md) · [Agent Skill](.agents/skills/flagguard-release-safety/SKILL.md)

</div>
