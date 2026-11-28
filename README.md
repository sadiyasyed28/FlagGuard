# 🛡️ FlagGuard

### Safer feature-flag releases. Human approval stays in control.

FlagGuard checks release risk in Flagsmith, explains the evidence, and prepares rollout and rollback plans.

**[Live Demo — FlagGuard website](https://flagguard-blzi.onrender.com)**

<sub>Simulated fixtures · Read-only · No live Flagsmith requests or flag changes</sub>

## Release gate

Describe a release → inspect flag state → evaluate checks → get a verdict → review the plan and receipt.

| Verdict | Meaning |
|---|---|
| **READY** | Required checks pass with available evidence. |
| **REVIEW REQUIRED** | Evidence is incomplete or needs human review. |
| **BLOCKED** | A critical check failed. Stop and investigate. |

Verdicts come from deterministic Python checks—not an LLM-generated safety score.

## Flagsmith integration

- **Track 2 · AI Agents & Feature Flags:** request parsing, targeted checks, evidence, and release guidance.
- **Track 4 · Flagsmith Agent Skills:** reusable [Release Safety Skill](skills/flagguard-release-safety/SKILL.md).

The real CLI workflow reads an authenticated Flagsmith project and is read-only by default. Writes require explicit opt-in, typed human confirmation, and read-back verification. See the [judge walkthrough](docs/judge_walkthrough.md).

The public web demo is a separate fixture-based experience. It does not connect to a live Flagsmith account or change flags.

## Architecture

| Part | Purpose |
|---|---|
| Python | Parsing, orchestration, deterministic checks and verdicts |
| Flagsmith CLI / API | Read flag and environment state; approved write path |
| FastAPI | Fixture-based web demo |
| Release Safety Receipt | Evidence, verdict, action status, secret redaction |
| Agent Skill | Repeatable workflow for compatible coding agents |

## Demo video

**Video:** [Add final walkthrough link here] — replace this placeholder once the voiceover edit is published.

## Tests

Latest recorded local run: **104 passed**.

Coverage includes request parsing, verdict rules, Flagsmith errors and redaction, approval/no-write behavior, failed-write handling, read-back verification, receipts, CLI exit codes, and demo safety checks.

```powershell
python -m pytest -v
```

## Evidence & limitations

- [Sample Release Safety Receipt](examples/sample_receipt.md)
- [Filtered-output comparison](examples/filtered_vs_unfiltered.md)
- [Benchmark methodology](docs/benchmark_methodology.md)
- [Release Safety Skill](skills/flagguard-release-safety/SKILL.md)

Context reduction is a character-based token estimate, not hosted-model token billing. The benchmark uses three scripted read-only trials and is not statistically conclusive.

---

*Toggle Wars · WeMakeDevs × Flagsmith*
