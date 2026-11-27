# FlagGuard

**Tagline:** *Ship behind flags. Release with confidence.*

FlagGuard is a release-safety agent for **Flagsmith** built for **Toggle Wars (WeMakeDevs × Flagsmith)** — targeting **Track 02 (AI Agents and Feature Flags)** and **Track 04 (Flagsmith Agent Skills)**.

---

## Problem

Before promoting a feature flag to production, developers manually check whether the flag exists, compare staging and production states, check whether an experiment split is still running, write a rollback plan, and hope nothing was missed. Those checks are scattered across the Flagsmith dashboard, CLI, and memory — and mistakes in production are costly.

## What FlagGuard Does

FlagGuard turns a plain-English release request into a controlled, evidence-backed workflow:

1. **Parses** the request into structured fields (`flagguard/parser.py`). Ask-for-clarification on ambiguous inputs; zero Flagsmith calls made.
2. **Fetches minimum Flagsmith state** via the official Flagsmith CLI (`--json` / `--jq`) with Admin API fallback (`flagguard/flagsmith_client.py`).
3. **Stops early** on a missing flag or invalid environment (`BLOCKED` after Check 1).
4. **Runs deterministic checks** (`flagguard/checks.py`) and computes a deterministic **plain-Python verdict** (`flagguard/verdict.py`): `READY`, `REVIEW REQUIRED`, or `BLOCKED`.
5. **Builds rollout and rollback plans** strictly from retrieved Flagsmith data and user input (`flagguard/planner.py`).
6. **Enforces an explicit human approval gate** (`flagguard/approval.py`): displays the exact CLI operation, current vs. proposed config, expected impact, and rollback command, and requires typing `<flag> <environment>` before any write.
7. **Executes once (no automatic retries)** and confirms the result via **Flagsmith read-back**.
8. **Writes a secret-redacted JSON audit report** to `reports/` (`flagguard/audit.py`).

**Core principle:** *The agent prepares and explains; the human decides.*

---

## Architecture

```text
CLI request
  -> Parser (Pydantic schema)             [flagguard/parser.py]
  -> Controlled Agent Workflow           [flagguard/agent.py]
       -> Flagsmith Client (CLI + API)   [flagguard/flagsmith_client.py]
  -> Deterministic Checks (3 + optional) [flagguard/checks.py]
  -> Deterministic Verdict Engine        [flagguard/verdict.py]
  -> Rollout & Rollback Planner          [flagguard/planner.py]
  -> Human Approval Controller           [flagguard/approval.py]
  -> Verified Write + Read-Back          [flagguard/approval.py]
  -> Redacted JSON Audit & Rich UI       [flagguard/audit.py, flagguard/cli.py]
```

---

## How Flagsmith Fits In

- **Flagsmith CLI (`v2.0.0`)** is the primary integration for listing environments, reading flag state/values/variants, and executing approved writes (`--yes --json`).
- **`--jq` filtering** reduces Flagsmith context payload size by **77.91%** (measured on `FlagGuard Demo`: `575` unfiltered vs. `127` filtered estimated context tokens; see [examples/filtered_vs_unfiltered.md](examples/filtered_vs_unfiltered.md)).
- **Flagsmith Admin API fallback** (`flagsmith api` / `FLAGSMITH_API_KEY`) is used for `GET /api/v1/environments/<ENV_KEY>/experiments/results/?feature=<FEATURE_ID>` and `featurestates/`. See [docs/verified_command_matrix.md](docs/verified_command_matrix.md).

---

## Deterministic Checks & Verdict Rules

### Checks (`flagguard/checks.py`)
1. **Check 1 — Flag existence and state:** Verifies target environment and flag retrieval. Missing flag or invalid environment is a critical `FAIL` and stops the workflow immediately.
2. **Check 2 — Environment parity:** Compares source (e.g. `Development`/staging) and target (`Production`) on `enabled`, `value`, `type`, and `variants` (keys, values, weights), reporting exact values.
3. **Check 3 — Experiment and variant awareness:** Reports multivariate variants/weights and queries Flagsmith experiment results. If experiment status/winner is unavailable (e.g., `"No experiment data found"`), returns `UNKNOWN` and falls back to multivariate configuration without inventing metrics.
4. **Optional — Release context:** Records user-supplied conditions (`--release-context`), returning `WARN` for review/unmet conditions or `SKIP` when omitted (never shown as `PASS`).

### Verdict Engine (`flagguard/verdict.py`)
Implemented in plain Python with no LLM involvement:
- Any `FAIL` → **`BLOCKED`**
- Any `WARN`, `UNKNOWN`, or missing/`SKIP` required check (Checks 1–3) → **`REVIEW REQUIRED`**
- All 3 required checks `PASS` (and optional release context `SKIP` or `PASS`) → **`READY`**

---

## Approval & Write Safety

- **Read-only by default:** Running `flagguard "<request>"` never writes to Flagsmith.
- **Explicit `--apply` + typed confirmation:** Even with `--apply`, the developer must type `<flag> <environment>` (e.g. `checkout_v2_3 Production`). Anything else cancels.
- **No automatic retries:** Failed writes are reported immediately without retry.
- **Mandatory read-back:** Write success is only claimed after `get_flag_state()` confirms the new state in Flagsmith.

---

## Token & Payload Measurement

`flagguard/token_metrics.py` measures CLI payload tokens using `char_div_4_estimate` (`is_estimate: true`) and separates them from actual hosted LLM provider usage (`actual_model_tokens: null` when the deterministic CLI path is used). See [examples/token_measurement.json](examples/token_measurement.json) and [examples/filtered_vs_unfiltered.md](examples/filtered_vs_unfiltered.md).

---

## Track 04: Agent Skill

The self-contained Agent Skill is located at:
- [skills/flagguard-release-safety/SKILL.md](skills/flagguard-release-safety/SKILL.md)

It packages the exact read-only-by-default workflow, verified Flagsmith CLI commands, deterministic check/verdict rules, typed approval gate, and read-back verification for coding agents.

---

## Setup (Windows PowerShell)

### 1. Prerequisites
- Python 3.11+ (verified on `Python 3.14.7`)
- [Flagsmith CLI](https://github.com/Flagsmith/flagsmith-cli) (`v2.0.0` verified)

### 2. Virtual Environment & Package Install
```powershell
git clone https://github.com/sadiyasyed28/FlagGuard.git
cd FlagGuard
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

### 3. Flagsmith CLI Installation & Authentication
```powershell
irm https://raw.githubusercontent.com/Flagsmith/flagsmith-cli/main/install.ps1 | iex
flagsmith --version
flagsmith login
flagsmith auth status
```

### 4. Environment Variables (Optional API Fallback)
Copy `.env.example` to `.env` (never commit `.env`):
```powershell
Copy-Item .env.example .env
```
Variables in `.env.example`:
- `FLAGSMITH_API_KEY=` (optional Admin API fallback key)
- `LLM_API_KEY=` (optional, if extending with a hosted LLM)

### 5. Disposable Demo Project Configuration
In a disposable Flagsmith project (`FlagGuard Demo`):
- Environments: `Development` (used as staging) and `Production`
- Multivariate feature: `checkout_v2_3` with variant `one_click_checkout` (weight `50`) and default `"control"` (implicit `50%`)
- `Development` enabled (`true`), `Production` disabled (`false`)

---

## Usage Examples

```powershell
# 1. Read-only audit (JSON output)
.\.venv\Scripts\flagguard.exe "Audit checkout_v2_3 in production" --project "FlagGuard Demo" --json

# 2. Blocked request (stops early after Check 1)
.\.venv\Scripts\flagguard.exe "Prepare nonexistent_flag for production" --project "FlagGuard Demo"

# 3. Release preparation (read-only by default, no --apply)
.\.venv\Scripts\flagguard.exe "Prepare checkout_v2_3 for production" --project "FlagGuard Demo"

# 4. Release preparation with approval gate (--apply)
.\.venv\Scripts\flagguard.exe "Prepare checkout_v2_3 for production" --project "FlagGuard Demo" --apply

# 5. Compare environments
.\.venv\Scripts\flagguard.exe "Compare staging and production for checkout_v2_3" --project "FlagGuard Demo"

# 6. Prepare a rollback
.\.venv\Scripts\flagguard.exe "Prepare a rollback for checkout_v2_3 in development" --project "FlagGuard Demo" --apply
```

## Running Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

All 39 unit tests run offline with mocked Flagsmith responses.

---

## Known Limitations

- Flagsmith CLI `v2.0.0` cannot rename features after creation (`checkout_v2_3` is used consistently).
- `"control"` is a reserved variant key in Flagsmith and serves as the implicit default value.
- Non-interactive CLI writes require `--yes`.
- When no experiment events exist in Flagsmith, `experiments/results/` returns `"No experiment data found"` (`winner: null`), so Check 3 reports `UNKNOWN` and falls back to multivariate weights.
- Hosted LLM provider tokens (`actual_model_tokens`) are `null` in deterministic CLI mode; payload token counts are explicitly labelled as estimates.

