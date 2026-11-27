# FlagGuard Sample Transcript

## Run 1 — Blocked Request (Fast Early Stop)

**User request:** `Prepare nonexistent_flag for production`

1. **Parser:** `flag="nonexistent_flag"`, `target_environment="production"`, `operation="prepare_release"`.
2. **Check 1 (`Flag existence and state`):** `FAIL` (critical) — Flag `nonexistent_flag` was not found in `Production`.
3. **Early Stop:** Workflow stops immediately after Check 1 (1 Flagsmith read, 0 parity/experiment reads).
4. **Verdict:** **`BLOCKED`**
5. **Write executed:** `false` (blocked).

---

## Run 2 — Main Flow (`checkout_v2_3` in `FlagGuard Demo`)

**User request:** `Prepare checkout_v2_3 for production`

1. **Parser:** `flag="checkout_v2_3"`, `source_environment="staging"` (mapped to `Development`), `target_environment="production"`, `operation="prepare_release"`, `read_only=false`.
2. **Deterministic Checks:**
   - **Check 1 (`Flag existence and state`):** `PASS` — `checkout_v2_3` exists in `Production` (`enabled=False`, `value='"control"'`).
   - **Check 2 (`Environment parity`):** `WARN` — Differences found between `Development` (`enabled=True`, `value='control'`) and `Production` (`enabled=False`, `value='"control"'`) on `[enabled, value]`. Variants match (`one_click_checkout`: weight `50.0`).
   - **Check 3 (`Experiment and variant awareness`):** `UNKNOWN` — `experiments/results/?feature=307743` returned `"No experiment data found"` (`winner=null`). Fallback to retrieved multivariate configuration: `one_click_checkout` (`50.0%`), implicit `control` (`50.0%`).
   - **Release context (optional):** `SKIP` — No user-supplied release context provided.
3. **Verdict:** **`REVIEW REQUIRED`**
4. **Rollout & Rollback Plan:**
   - **Proposed operation:** `flagsmith flag enable checkout_v2_3 -p 56860 -e <ENV_KEY:Production> --yes --json`
   - **Rollback operation:** `flagsmith flag disable checkout_v2_3 -p 56860 -e <ENV_KEY:Production> --yes --json`
5. **Human Approval Gate:**
   - Displays flag, environment, current vs. proposed config, exact CLI command, expected impact, and rollback command.
   - Requires typing `checkout_v2_3 Production` to approve; anything else cancels.
6. **Audit Report:**
   - Written to `reports/audit_<timestamp>_checkout_v2_3.json` with all credentials redacted.

