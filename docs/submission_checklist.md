# FlagGuard Hackathon Submission Checklist

**Deadline:** November 29, 2026, 8:00 PM IST

## Completed and Repository-Verified Work

- [x] Core CLI, parser, Flagsmith client (CLI + API fallback), 3 deterministic checks, deterministic verdict engine, planner, approval gate, audit logger, Release Safety Receipt, and token metrics implemented.
- [x] Actionable risk explanations (`why_it_matters`, `human_review_required`) and severity-grouped CLI/audit output implemented.
- [x] Offline unit test suite: **48/48 tests passing** in the latest validation (`pytest -q`).
- [x] Verified Flagsmith command matrix ([docs/verified_command_matrix.md](verified_command_matrix.md)).
- [x] Track 04 Agent Skill ([skills/flagguard-release-safety/SKILL.md](../skills/flagguard-release-safety/SKILL.md)).
- [x] Reproducible character-based token estimate (`examples/token_measurement.json`) and 3-trial benchmark (`docs/benchmark_methodology.md`, `examples/benchmark_results.json`).
- [x] Complete setup and usage [README.md](../README.md), demo script ([docs/demo_video_script.md](demo_video_script.md)), and rehearsal checklist ([docs/demo_rehearsal_checklist.md](demo_rehearsal_checklist.md)).
- [x] Secret hygiene verified (`.env`, `.venv`, generated `reports/audit_*.json` gitignored).

## Completed but Manually Validated Work

- [x] Live `FlagGuard Demo` (`56860`) CLI rehearsal (`BLOCKED`, read-only `REVIEW REQUIRED`, rejected approval, approved write + read-back + restore in `Development`).
- [x] Real Agent Skill validation inside an Antigravity coding-agent session (not separately tested in external third-party runners).
- [x] Clean-clone setup verification in an isolated temporary directory (`48` tests passed, read-only demo `exit 0`; see [clean_setup_validation.md](clean_setup_validation.md)).
- [x] Repository pushed to `origin/main` (note: any subsequent documentation-only commits must be pushed after review).

## Remaining External Actions (User Authorization Required)

- [ ] **Commit and push** any reviewed documentation updates (`git push origin main`) and confirm GitHub repository visibility is **Public**.
- [ ] **Record demo video (~3 min):** Follow `docs/demo_video_script.md` and `docs/demo_rehearsal_checklist.md`.
- [ ] **Upload demo video** (YouTube/Loom/etc. as required by WeMakeDevs).
- [ ] **Submit on WeMakeDevs** before **Nov 29, 2026, 8:00 PM IST** (select Track 02 and Track 04 if allowed, confirm all team members registered).
- [ ] *(Optional bonus)* Star Flagsmith on GitHub per PRD Section 17.
