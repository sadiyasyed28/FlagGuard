# FlagGuard
### Safer feature-flag releases, with a human in control.

FlagGuard helps developers check release risk before changing a feature flag. It gathers relevant flag data, runs deterministic checks, explains the evidence, and prepares a rollout and rollback plan.

**[Try the live demo](https://flagguard-blzi.onrender.com)**  
*Simulated and read-only: no live Flagsmith requests or flag changes.*

## What problem does it solve?

A release can go wrong when environments drift, a flag is missing, experiment evidence is incomplete, or rollback is unclear. FlagGuard brings those checks into one repeatable workflow.

## How it works

1. Describe a release task in plain English.
2. FlagGuard identifies the operation and required checks.
3. It reads the relevant state and evaluates the evidence.
4. It returns a verdict and recommended action.
5. It prepares a rollout/rollback plan and a redacted Release Safety Receipt.

| Verdict | Meaning |
|---|---|
| **READY** | Required checks passed with the available evidence. |
| **REVIEW REQUIRED** | Evidence is incomplete, unknown, or needs human review. |
| **BLOCKED** | A critical check failed; stop and investigate. |

The verdict engine is deterministic Python logic. It does not use an LLM to invent a safety score.

## Flagsmith + hackathon tracks

- **Track 2 — AI Agents & Feature Flags:** an agent-style workflow for interpreting release requests, selecting relevant checks, and presenting evidence and next steps.
- **Track 4 — Flagsmith Agent Skills:** a reusable [FlagGuard Release Safety Skill](skills/flagguard-release-safety/SKILL.md) with the CLI workflow, safety rules, and verification steps.

The real CLI workflow reads a Flagsmith account and supports read-only checks by default. Production-impacting actions require explicit opt-in and typed confirmation, followed by read-back verification. For a safe, reproducible judge walkthrough, see [Real Flagsmith walkthrough](docs/judge_walkthrough.md). The public web demo is a separate simulated fixture experience.

## Technical overview

- **Python:** request parsing, workflow orchestration, deterministic checks and verdicts.
- **Flagsmith CLI / API paths:** retrieve flag and environment data; controlled write path for explicitly approved CLI runs.
- **FastAPI:** serves the simulated web demo.
- **JSON receipt:** records verdict, evidence, and action status with secret redaction.
- **Agent Skill:** packages the workflow for compatible coding agents.

## Demo video

**Video slot:** Add the final walkthrough link here after the voiceover edit is complete (YouTube or a GitHub Release asset).

## Tests

Latest recorded local validation: **104 passed**.

The suite covers:
- request parsing and operation-specific check selection;
- READY / REVIEW REQUIRED / BLOCKED verdict rules;
- Flagsmith client responses, missing flags, errors, and secret redaction;
- approval gates, no-write-on-rejection, no automatic retry, and read-back verification;
- Release Safety Receipt and audit output;
- CLI behavior and exit codes;
- judge acceptance scenarios and the simulated web demo's read-only boundary.

The web-demo acceptance tests also cover all three verdict scenarios, clarification, invalid input, and the absence of mutation methods.

Run locally:

```powershell
python -m pytest -v
```

## Evidence and limitations

- [Release Safety Receipt example](examples/sample_receipt.md)
- [Filtered-output measurement](examples/filtered_vs_unfiltered.md)
- [Benchmark methodology](docs/benchmark_methodology.md)
- [Agent Skill](skills/flagguard-release-safety/SKILL.md)

The reported context reduction is a character-based token estimate, not hosted-model billing tokens. The benchmark uses three scripted, read-only trials and is not statistically conclusive. The browser demo uses fixtures; it does not connect to a live Flagsmith account or execute changes.

---

*Built for Toggle Wars · WeMakeDevs × Flagsmith*
