# FlagGuard Demo Video Script (~3 Minutes)

**Target:** Toggle Wars — Track 02 (AI Agents & Feature Flags) + Track 04 (Flagsmith Agent Skills)

---

## 1. Opening & Problem Statement (~20s)

- **Narration:** "Before promoting a feature flag to production, developers manually check if the flag exists, compare staging and production, check whether an A/B split is still running, and write a rollback plan. Mistakes in production are costly. I built **FlagGuard** — a release-safety agent for Flagsmith."
- **Visual:** Terminal open in `D:\togglewars\FlagGuard` showing `README.md` or `flagguard --help`.

## 2. Run 1 — BLOCKED Fast Early Stop (~30s)

- **Command:**
  ```powershell
  .\.venv\Scripts\flagguard.exe "Prepare nonexistent_flag for production" --project 56860
  ```
- **Narration:** "First, if I ask FlagGuard to prepare a flag that doesn't exist, Check 1 fails immediately, stops without making extra Flagsmith calls, and returns `BLOCKED`."
- **Visual:** Show 1-row Rich table (`Flag existence and state: FAIL`) and `Verdict: BLOCKED`.

## 3. Run 2 — Main Approved Workflow (~2 minutes)

- **Command:**
  ```powershell
  .\.venv\Scripts\flagguard.exe "Prepare checkout_v2_3 for production" --project 56860 --apply
  ```
  *(Note: For a live write demo without altering Production, you can target `development` or restore `Production` immediately after using `flagsmith flag disable checkout_v2_3 -p 56860 -e <PROD_ENV_KEY> --yes --json`.)*
- **Show in order:**
  1. Parsed request & Development vs. Production values.
  2. Check 1 (`PASS`), Check 2 (`WARN` — exact differences on `enabled` and `value`), Check 3 (`UNKNOWN` — Flagsmith returned `"No experiment data found"`, falling back to `one_click_checkout` 50% / `control` 50%), Release context (`SKIP`).
  3. `Verdict: REVIEW REQUIRED` with reasons.
  4. Rollout & rollback plans + exact `Human Approval Required` panel.
  5. Type `checkout_v2_3 Production` (or `checkout_v2_3 Development`).
  6. Write executes once, Flagsmith read-back confirms `verified=True`, and JSON audit report path in `reports/` is shown.

## 4. Closing — Flagsmith, Token Savings & Track 04 Skill (~20s)

- **Narration:** "FlagGuard uses the Flagsmith CLI with `--jq` filtering and Admin API fallback for experiment results. Filtering reduced Flagsmith context from 575 to 127 estimated tokens — a 77.91% reduction. And the same workflow is packaged as a self-contained Track 04 Agent Skill in `skills/flagguard-release-safety/SKILL.md`."
- **Visual:** Briefly show `examples/token_measurement.json` and `skills/flagguard-release-safety/SKILL.md`.

