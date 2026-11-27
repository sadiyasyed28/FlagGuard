---
name: flagguard-release-safety
description: Release-safety workflow for Flagsmith feature flags using the Flagsmith CLI. Use when a developer asks to prepare a feature flag for production, audit a flag in an environment, compare staging/development and production, or prepare a rollback.
---

# FlagGuard Release-Safety Skill

**Purpose:** Inspect real Flagsmith configuration using token-efficient `--jq` CLI queries, run deterministic release-safety checks, produce an evidence-backed verdict plus rollout/rollback plans, enforce explicit human approval before any write, verify writes via read-back, and output a sanitized audit summary.

## Safety Rules (Non-Negotiable)

1. **Read-only by default.** Never modify Flagsmith state during an audit, comparison, or release-preparation request.
2. **No production write without explicit human approval.** The human must type the exact `<flag> <environment>` confirmation after seeing the exact CLI command, current vs. proposed config, expected impact, and rollback command.
3. **No autonomous approval.** Never treat `"prepare the release"`, `"yes"`, or `--apply` alone as permission to write.
4. **No invented experiment metrics.** If Flagsmith returns no experiment data or `winner: null`, report `UNKNOWN` and fall back to retrieved multivariate variant weights.
5. **No automatic retry of failed writes.** Report the failure and stop.
6. **Mandatory read-back verification.** After any approved write, re-read the flag state from Flagsmith to confirm the change took effect.
7. **No credential exposure.** Never print, log, or store `api_key` values, `FLAGSMITH_API_KEY`, or tokens.

## Supported Requests & Required Inputs

- `Prepare <flag> for <target_env>` (optionally `from <source_env>`)
- `Audit <flag> in <target_env>` (read-only)
- `Compare <source_env> and <target_env> for <flag>` (read-only)
- `Prepare a rollback for <flag> [in <target_env>]`

**Ambiguity handling:** If the flag, target environment, or operation is missing or ambiguous, ask **one** clarifying question and make zero Flagsmith calls.

## Workflow Overview

1. **Parse request** into `flag`, `target_environment`, `source_environment` (if needed), `operation`, and optional `release_context`.
2. **Check 1 — Flag existence and state (minimum read first):**
   - Resolve environment key via `flagsmith environment list -p <PROJECT> --jq ".[] | {id, name, api_key}"` (keep `api_key` in memory only; never print it).
   - Fetch target flag via `flagsmith flag get <FLAG> -p <PROJECT> -e <ENV_KEY> --jq "{feature, type, description, enabled, value, variants}"`.
   - **Early stop:** If the environment is invalid or the flag does not exist, mark Check 1 `FAIL` (critical), set verdict to `BLOCKED`, and make **no further Flagsmith calls**.
3. **Check 2 — Environment parity:**
   - For `prepare_release` or `compare`, fetch source environment state using the same `--jq` filter.
   - Compare `enabled`, `value`, `type`, and `variants` (keys, values, weights). Report exact differences (`PASS` if identical, `WARN` if different, `SKIP` if single-environment `audit`).
4. **Check 3 — Experiment and variant awareness:**
   - Resolve feature ID via `flagsmith feature get <FLAG> -p <PROJECT> --jq "{id, name}"`.
   - Query experiment results via `flagsmith api "api/v1/environments/<ENV_KEY>/experiments/results/?feature=<FEATURE_ID>" --jq "{feature, variants, statistics}"`.
   - If `winner` is `null` or `"No experiment data found"`, mark Check 3 `UNKNOWN` and fall back to multivariate `variants` and `weight` from `flag get`.
5. **Optional — Release context:**
   - If user supplied release conditions (e.g., `"needs QA sign-off"`), record them (`WARN` if unmet/requiring confirmation). Otherwise mark `SKIP` (never `PASS`).
6. **Deterministic Verdict:**
   - Any critical `FAIL` → `BLOCKED`
   - Any `WARN`, `UNKNOWN`, or missing/`SKIP` required check (Checks 1–3) → `REVIEW REQUIRED`
   - All 3 required checks `PASS` → `READY`
7. **Rollout & Rollback Plan:**
   - Build strictly from retrieved Flagsmith values and user input. If previous state was unreliable, state rollback is not fully verified.
8. **Approval Gate & Write (only when explicitly requested):**
   - Display flag, environment, current vs. proposed config, exact `flagsmith flag ... --yes --json` command, expected impact, and rollback command.
   - Require exact `<flag> <environment>` typed confirmation.
   - Execute once (no retry), then read back via `flagsmith flag get` to verify.
9. **Audit Report:**
   - Write sanitized JSON report to `reports/` (or run `flagguard "<request>" --project <PROJECT> [--apply]`).

## Verified Flagsmith Command Matrix (`flagsmith v2.0.0`)

| Operation | Verified CLI Command |
|---|---|
| Check auth | `flagsmith auth status` |
| List environments (filtered) | `flagsmith environment list -p <PROJECT> --jq ".[] \| {id, name}"` |
| Get feature ID (filtered) | `flagsmith feature get <FLAG> -p <PROJECT> --jq "{id, name}"` |
| Get flag state & variants (filtered) | `flagsmith flag get <FLAG> -p <PROJECT> -e <ENV_KEY> --jq "{feature, type, description, enabled, value, variants}"` |
| Get experiment results (API via CLI) | `flagsmith api "api/v1/environments/<ENV_KEY>/experiments/results/?feature=<FEATURE_ID>" --jq "{feature, variants, statistics}"` |
| Enable flag (non-interactive) | `flagsmith flag enable <FLAG> -p <PROJECT> -e <ENV_KEY> --yes --json` |
| Disable flag / rollback (non-interactive) | `flagsmith flag disable <FLAG> -p <PROJECT> -e <ENV_KEY> --yes --json` |
| Update value / weight (non-interactive) | `flagsmith flag update <FLAG> -p <PROJECT> -e <ENV_KEY> --value <VAL> --weight <KEY>=<PCT> --yes --json` |

## Example Prompts & Expected Outcomes

- `"Prepare nonexistent_flag for production"` → Stops after Check 1 (`FAIL`), Verdict: **`BLOCKED`**.
- `"Audit checkout_v2_3 in production"` → Read-only, skips source env, Verdict: **`REVIEW REQUIRED`** (Check 2 `SKIP`, Check 3 `UNKNOWN`).
- `"Prepare checkout_v2_3 for production"` → Compares `Development` vs `Production`, Verdict: **`REVIEW REQUIRED`**, shows rollout/rollback plan, waits for `<flag> <environment>` confirmation before any write.

## Known Limitations

- Flagsmith CLI v2.0.0 cannot rename a feature (`feature update` only supports `--description`, `--archive`, `--unarchive`).
- `"control"` is a reserved variant key in Flagsmith and acts as the implicit default value.
- Non-interactive writes require `--yes`.
- If no experiment events are recorded in Flagsmith, `experiments/results/` returns `"No experiment data found"` with `winner: null`, so Check 3 reports `UNKNOWN`.

