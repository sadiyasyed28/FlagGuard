# 🛡️ FlagGuard

### Release with evidence. Keep humans in control.

FlagGuard is a release-safety assistant for Flagsmith feature flags. It checks the state behind a release, highlights risk, and gives you a decision you can explain—not just a green light.

> **The release gate:** inspect → verify → decide → plan

**[▶ Open the interactive demo](https://flagguard-blzi.onrender.com)**

<sub>Public demo · Simulated fixtures · Read-only · No live Flagsmith calls or flag changes</sub>

## Why FlagGuard?

Feature-flag releases can get messy when environments drift, a flag is missing, experiment evidence is thin, or rollback is unclear. FlagGuard turns those checks into one repeatable workflow.

## From request to release decision

1. **Ask naturally** — describe the flag and target environment.
2. **Inspect** — retrieve the relevant state and evidence.
3. **Evaluate** — run deterministic checks against the release.
4. **Decide** — receive a verdict with the reasons behind it.
5. **Prepare** — get a rollout plan, rollback plan, and redacted Release Safety Receipt.

### The three verdicts

| Verdict | What it means |
|---|---|
| 🟢 **READY** | Required checks passed with the available evidence. |
| 🟡 **REVIEW REQUIRED** | Evidence is incomplete, unknown, or needs a human decision. |
| 🔴 **BLOCKED** | A critical check failed. Stop and investigate. |

FlagGuard's verdict engine is deterministic Python logic. An LLM does not invent a safety score.

## Built around Flagsmith

- **Track 2 · AI Agents & Feature Flags** — interpret release requests, select checks, and present evidence and next steps.
- **Track 4 · Flagsmith Agent Skills** — package the workflow as a reusable [Release Safety Skill](skills/flagguard-release-safety/SKILL.md).

The **real CLI workflow** reads your Flagsmith account and is read-only by default. A write requires explicit opt-in and typed human confirmation, then read-back verification. Follow the [judge walkthrough](docs/judge_walkthrough.md) to see this safely.

The browser demo is intentionally separate: it uses fixtures so judges can explore the verdicts without connecting credentials or changing flags.

## Under the hood

| Component | Role |
|---|---|
| Python workflow | Parse requests, orchestrate checks, calculate verdicts |
| Flagsmith CLI / API | Retrieve flag and environment data; controlled approved-write path |
| FastAPI | Serve the fixture-based browser demo |
| Release Safety Receipt | Record verdict, evidence, and action status with secret redaction |
| Agent Skill | Make the workflow reusable in compatible coding agents |

## 🎬 Demo video

**Coming next:** final walkthrough with voiceover. Add the published video link here when the edit is complete.

## Quality checks

Latest recorded local validation: **104 passed**.

Coverage includes request parsing, operation-specific checks, all three verdicts, Flagsmith errors and secret redaction, approval boundaries, rejection without writes, no automatic retry, read-back verification, receipt generation, CLI exit codes, and the simulated demo's safety boundary.

Run the tests locally:

```powershell
python -m pytest -v
```

## Evidence & honest limits

- [Example Release Safety Receipt](examples/sample_receipt.md)
- [Filtered-output comparison](examples/filtered_vs_unfiltered.md)
- [Benchmark methodology](docs/benchmark_methodology.md)
- [Release Safety Skill](skills/flagguard-release-safety/SKILL.md)

The context reduction is a **character-based token estimate**, not measured hosted-model billing tokens. The benchmark uses three scripted, read-only trials and is not statistically conclusive. The public browser demo uses fixtures; it does not connect to a live Flagsmith account or execute changes.

---

*Built for Toggle Wars · WeMakeDevs × Flagsmith*
