# FlagGuard Pre-Recording & Demo Rehearsal Checklist

## Pre-Recording Safety & Readiness Checklist

- [ ] **Correct repository version:** `git status -s` is clean on `main` and `.\.venv\Scripts\python.exe -m pytest -v` passes (43/43).
- [ ] **Correct demo project:** Using disposable `FlagGuard Demo` (`56860`) only. `My first project` is untouched.
- [ ] **No production credentials:** `.env` is not printed; `flagsmith auth status` uses keychain; no SDK keys appear in terminal output.
- [ ] **Expected starting feature state:**
  - `Development` (`121650`): `checkout_v2_3` `enabled: true`, `value: "control"`, `one_click_checkout` weight `50`.
  - `Production` (`121651`): `checkout_v2_3` `enabled: false`, `value: "\"control\""`, `one_click_checkout` weight `50`.
- [ ] **Approval flow ready:** Typed confirmation format is `checkout_v2_3 Development`.
- [ ] **Audit output location:** `reports/` exists and `reports/audit_*.json` is gitignored.

## Reproducible Demo Sequence

1. **BLOCKED Run (A):**
   ```powershell
   .\.venv\Scripts\flagguard.exe "Prepare nonexistent_flag for production" --project 56860
   ```
   Expected: `exit 1`, `Overall Verdict: BLOCKED`, Check 1 `FAIL`.

2. **Main Inspection Run (B, C, D, H):**
   ```powershell
   .\.venv\Scripts\flagguard.exe "Prepare checkout_v2_3 for production" --project 56860
   ```
   Expected: `exit 0`, `Overall Verdict: REVIEW REQUIRED`, findings ordered `WARN` → `UNKNOWN` → `SKIP` → `PASS`, `attempted=False`.

3. **Approved Write & Read-Back in Disposable `Development` (E, F, G, H):**
   ```powershell
   "checkout_v2_3 Development" | .\.venv\Scripts\flagguard.exe "Prepare a rollback for checkout_v2_3 in development" --project 56860 --apply
   ```
   Expected: `exit 0`, `Approval: GRANTED`, `Execution: attempted=True, success=True, verified=True`.

4. **Demo Environment Reset:**
   ```powershell
   "checkout_v2_3 Development" | .\.venv\Scripts\flagguard.exe "Prepare checkout_v2_3 for development" --project 56860 --apply
   ```
   Expected: `exit 0`, `verified=True`, `Development` restored to `enabled=true`.

5. **Agent Skill & Honest Benchmark (I, J):**
   - Show [skills/flagguard-release-safety/SKILL.md](../skills/flagguard-release-safety/SKILL.md).
   - Show [examples/benchmark_results.json](../examples/benchmark_results.json) and [examples/token_measurement.json](../examples/token_measurement.json).
