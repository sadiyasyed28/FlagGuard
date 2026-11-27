# FlagGuard Benchmark Methodology

## 1. Objective

Compare a manual Flagsmith CLI/API release-safety inspection against the FlagGuard workflow on one identical, reproducible task using the disposable `FlagGuard Demo` project (`56860`).

## 2. Identical Benchmark Task

> "Inspect the `checkout_v2_3` feature in the `Development` and `Production` demo environments, identify differences, inspect experiment or variant information where available, and prepare a release-safety decision."

## 3. Starting Conditions

- **Project:** `FlagGuard Demo` (ID: `56860`)
- **Feature:** `checkout_v2_3` (ID: `307743`, `multivariate`, variant `one_click_checkout` at `50%` weight)
- **Environments:** `Development` (`enabled: true`, `value: "control"`), `Production` (`enabled: false`, `value: "\"control\""`)
- **Authentication:** `flagsmith` CLI v2.0.0 authenticated via keychain
- **Safety:** Read-only only; `Production` is never modified.

## 4. Manual Baseline Procedure (5 CLI Commands)

Executed sequentially via Python `subprocess.run` (measuring raw command execution without human typing or reading time):

1. `flagsmith environment list -p 56860 --json`
2. `flagsmith flag get checkout_v2_3 -p 56860 -e <DEV_ENV_KEY> --json`
3. `flagsmith flag get checkout_v2_3 -p 56860 -e <PROD_ENV_KEY> --json`
4. `flagsmith feature get checkout_v2_3 -p 56860 --json`
5. `flagsmith api "api/v1/environments/<PROD_ENV_KEY>/experiments/results/?feature=307743" --json`

Followed by comparing `enabled`, `value`, and `variants` between `Development` and `Production`.

## 5. FlagGuard Procedure (1 CLI Command)

Executed via `.\.venv\Scripts\flagguard.exe`:

1. `flagguard "Prepare checkout_v2_3 for production" --project 56860`

Produces structured parsing, deterministic checks, `REVIEW REQUIRED` verdict, rollout/rollback plans, and a redacted JSON audit report in `reports/`.

## 6. Metrics & Formulas

- `Absolute time difference (s) = Manual time (s) - FlagGuard time (s)`
- `Time reduction (%) = ((Manual time - FlagGuard time) / Manual time) * 100`
- `Command-count difference = Manual commands - FlagGuard commands`

## 7. Separation of Token Estimates

Context token comparisons in [examples/token_measurement.json](../examples/token_measurement.json) and [examples/filtered_vs_unfiltered.md](../examples/filtered_vs_unfiltered.md) are **character-to-token estimates** (`char_div_4_estimate`, `is_estimate: true`) of Flagsmith CLI payloads. FlagGuard's deterministic CLI workflow does **not** invoke a hosted LLM, so `actual_model_tokens` is `null`, and estimated payload reduction is **not** reported as measured LLM API token savings.
