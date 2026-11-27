# FlagGuard Hackathon Submission Checklist

**Deadline:** November 29, 2026, 8:00 PM IST

## Completed (Verified in Repository)

- [x] Core CLI, parser, Flagsmith client (CLI + API fallback), 3 deterministic checks, deterministic verdict engine, planner, approval gate, audit logger, and token metrics implemented.
- [x] Phase 6 actionable risk explanations and severity-grouped CLI/audit output implemented.
- [x] Phase 7 honest developer time benchmark methodology and results recorded (`docs/benchmark_methodology.md`, `examples/benchmark_results.json`).
- [x] 43/43 unit tests passing (`pytest -v`).
- [x] Verified command matrix ([docs/verified_command_matrix.md](verified_command_matrix.md)).
- [x] Track 04 Agent Skill ([skills/flagguard-release-safety/SKILL.md](../skills/flagguard-release-safety/SKILL.md)).
- [x] Reproducible token measurement & sample artifacts in `examples/`.
- [x] Complete setup and usage [README.md](../README.md).
- [x] Updated demo script ([docs/demo_video_script.md](demo_video_script.md)) and pre-recording rehearsal checklist ([docs/demo_rehearsal_checklist.md](demo_rehearsal_checklist.md)).
- [x] Secret hygiene verified (`.env`, `.venv`, generated `reports/audit_*.json` gitignored).

## Manual Actions Remaining (External / User Authorization Required)

- [ ] **Push latest commits to public GitHub repository:** Run `git push origin main` and verify repository visibility is Public.
- [ ] **Record demo video (~3 min):** Follow `docs/demo_video_script.md` and `docs/demo_rehearsal_checklist.md`.
- [ ] **Upload demo video** (YouTube/Loom/etc. as required by WeMakeDevs).
- [ ] **Submit on WeMakeDevs** before **Nov 29, 2026, 8:00 PM IST** (select Track 02 and Track 04 if allowed, confirm all team members registered).
- [ ] *(Optional bonus)* Star Flagsmith on GitHub per PRD Section 17.
