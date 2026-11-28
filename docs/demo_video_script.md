# FlagGuard Demo Video Script (Silent, ~2:30)

**Format:** Silent 2D motion graphics + authentic terminal capture (no voiceover, no synthetic presenter).
**Project:** Disposable `FlagGuard Demo` (`56860`) | **Feature:** `checkout_v2_3` | **Environments:** `Development` (`121650`), `Production` (`121651`)

---

## Scene 1 — Opening: The Release-Risk Problem (0:00–0:15)

- **Motion Graphic (Purple/Lilac + Lime):** Simple toggle switch icon between `DEV (ON)` and `PROD (OFF)` with floating check icons (`Exists?`, `Drift?`, `Experiment?`, `Rollback?`).
- **On-Screen Text:**
  > *Feature flags ship fast.*
  > *Manual pre-release checks are scattered.*
  > **FlagGuard** — *Checks, verdict, approval, and receipt before you flip the switch.*

---

## Scene 2 — Real `BLOCKED` Case (0:15–0:35)

- **On-Screen Callout:** *1. Missing flag → blocked before extra calls*
- **Authentic Terminal Command:**
  ```powershell
  .\.venv\Scripts\flagguard.exe "Prepare nonexistent_flag for production" --project 56860
  ```
- **Highlight in Terminal:**
  - `Overall Verdict: BLOCKED` (exit `1`)
  - `Flag existence and state` = `FAIL`, `Review?: Yes`
  - Early stop: no parity or experiment calls executed.

---

## Scene 3 — Real `REVIEW REQUIRED` Read-Only Inspection (0:35–1:15)

- **On-Screen Callout:** *2. Real Flagsmith state → evidence-backed verdict (read-only)*
- **Authentic Terminal Command:**
  ```powershell
  .\.venv\Scripts\flagguard.exe "Prepare checkout_v2_3 for production" --project 56860
  ```
- **Highlight in Terminal:**
  - `Overall Verdict: REVIEW REQUIRED` (`attempted=False`)
  - **Findings (Highest Risk First):**
    1. `Environment parity` (`WARN`) — `Development` (`enabled=True`, `value='control'`) vs. `Production` (`enabled=False`, `value='"control"'`) + *Why it matters* + *Next Action*.
    2. `Experiment and variant awareness` (`UNKNOWN`) — Flagsmith returned `"No experiment data found"`, falling back honestly to `one_click_checkout` (`50.0%`).
    3. `Release context` (`SKIP`) & `Flag existence and state` (`PASS`).
  - **Release Safety Receipt** panel at bottom (`Pre-Action State`, `Recommended`, `Approval: NOT_REQUESTED (read-only)`, `Rollback`, `Audit JSON` path).

---

## Scene 4 — Human Approval Gate, Disposable Write, Read-Back & Restore (1:15–2:00)

- **On-Screen Callout:** *3. Explicit typed approval → verified write in disposable Development*
- **Safety Note on Screen:** *Production is never modified.*
- **Authentic Terminal Command (Disable in disposable `Development`):**
  ```powershell
  .\.venv\Scripts\flagguard.exe "Prepare a rollback for checkout_v2_3 in development" --project 56860 --apply
  ```
- **Highlight in Terminal:**
  1. `Human Approval Required` panel showing current vs. proposed config, exact `flagsmith flag disable` command, expected impact, and rollback command.
  2. Type `checkout_v2_3 Development` at the prompt.
  3. `Approval: GRANTED`, `Executed Action`, `Read-Back: VERIFIED`, and `Audit JSON` path.
- **Restore Original `Development` State:**
  ```powershell
  "checkout_v2_3 Development" | .\.venv\Scripts\flagguard.exe "Prepare checkout_v2_3 for development" --project 56860 --apply
  ```
- **Highlight:** `Read-Back: VERIFIED` (`Development` restored to `enabled=True`).

---

## Scene 5 — Agent Skill & Honest Benchmark (2:00–2:20)

- **Visual:** Clean split card showing `skills/flagguard-release-safety/SKILL.md` (left) and verified numbers from `examples/benchmark_results.json` & `examples/token_measurement.json` (right).
- **On-Screen Text:**
  - **Track 04 Agent Skill:** `skills/flagguard-release-safety/SKILL.md` — validated in an Antigravity coding-agent session against `FlagGuard Demo` (read-only + safety checks).
  - **Developer Effort (`examples/benchmark_results.json`, 3 paired trials):** `5` Flagsmith CLI/API commands → `1` FlagGuard command (`-4` commands), with structured risk findings & audit receipt. *(Scripted 5-command baseline was faster in raw runtime: `5.833s` vs. `14.659s` median.)*
  - **Payload Filtering (`examples/token_measurement.json`):** `--jq` reduced Flagsmith context from `575` to `127` **estimated character-based tokens** (`77.91%`; `actual_model_tokens: null`).

---

## Scene 6 — Closing (2:20–2:30)

- **Motion Graphic:** Toggle switch locks behind a clean lime shield outline.
- **On-Screen Text:**
  > **FlagGuard**
  > *Guard the flag. Keep the human in charge.*
  > `github.com/sadiyasyed28/FlagGuard`
