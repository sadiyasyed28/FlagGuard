# FlagGuard Demo Video Script (~3 Minutes)

**Target:** Toggle Wars — Track 02 (AI Agents & Feature Flags) + Track 04 (Flagsmith Agent Skills)
**Project:** `FlagGuard Demo` (`56860`) | **Feature:** `checkout_v2_3` (`307743`) | **Environments:** `Development`, `Production`

---

## 1. Opening & Problem Statement (~20s)

- **Narration:** "Before promoting a feature flag to production, developers run multiple CLI or dashboard checks, manually diff staging and production, check whether an A/B split is running, and write a rollback plan. Mistakes in production are costly. I built **FlagGuard** — a release-safety agent for Flagsmith."
- **Visual:** Terminal in `D:\togglewars\FlagGuard` showing `README.md`.

## 2. Run 1 — BLOCKED Fast Early Stop (~25s)

- **Command:**
  ```powershell
  .\.venv\Scripts\flagguard.exe "Prepare nonexistent_flag for production" --project 56860
  ```
- **Show:**
  - `Overall Verdict: BLOCKED`
  - Check 1 (`Flag existence and state`) = `FAIL`, `Review?: Yes`
  - Early stop: workflow halts immediately without extra parity/experiment calls.

## 3. Run 2 — Main Inspection, Actionable Findings & Approved Disposable Write (~90s)

- **Step 3A — Inspect `checkout_v2_3` across `Development` vs `Production` (Read-Only):**
  ```powershell
  .\.venv\Scripts\flagguard.exe "Prepare checkout_v2_3 for production" --project 56860
  ```
  - **Show:**
    - `FlagGuard Verdict`: **`REVIEW REQUIRED`**
    - `Findings (Highest Risk First)`:
      1. `Environment parity` (`WARN`, `Review?: Yes`) — `[enabled, value]` differences, *Why it matters*, *Next Action*.
      2. `Experiment and variant awareness` (`UNKNOWN`, `Review?: Yes`) — Flagsmith returned `"No experiment data found"`, falling back honestly to `one_click_checkout` (`50.0%`).
      3. `Release context` (`SKIP`, `Review?: No`)
      4. `Flag existence and state` (`PASS`, `Review?: No`)
    - `Execution & Audit`: `attempted=False`, redacted JSON report path in `reports/`.

- **Step 3B — Approval Gate, Approved Write & Read-Back Verification (in disposable `Development`):**
  ```powershell
  .\.venv\Scripts\flagguard.exe "Prepare a rollback for checkout_v2_3 in development" --project 56860 --apply
  ```
  - **Show:**
    1. `Human Approval Required` panel with current vs. proposed config, exact `flagsmith flag disable` command, expected impact, and rollback command.
    2. Type `checkout_v2_3 Development` to approve.
    3. Write executes once (`attempted=True`), Flagsmith read-back confirms `verified=True` (`enabled=False`), and redacted JSON audit report is written to `reports/`.
  - **Restore `Development` after demo:**
    ```powershell
    "checkout_v2_3 Development" | .\.venv\Scripts\flagguard.exe "Prepare checkout_v2_3 for development" --project 56860 --apply
    ```

## 4. Closing — Track 04 Skill & Honest Benchmark (~25s)

- **Narration:** "The same workflow is packaged as a self-contained Track 04 Agent Skill in `skills/flagguard-release-safety/SKILL.md`. On our honest single-run benchmark (`examples/benchmark_results.json`), FlagGuard reduces user commands from 5 to 1 while adding structured risk explanations, rollback planning, and a redacted audit trail (6.003s vs 4.382s for a zero-think-time 5-command script). Separately, `--jq` filtering reduces estimated Flagsmith payload tokens by 77.91% (`575` to `127` estimated tokens)."
- **Visual:** Show `skills/flagguard-release-safety/SKILL.md` and `examples/benchmark_results.json`.
