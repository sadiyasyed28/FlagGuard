# Phase 18 — GitHub Actions CI Validation Report

**Date:** 2026-11-28
**Workflow File:** `.github/workflows/ci.yml`

---

## 1. What CI Does

- **Triggers:** `push` to `main` and `pull_request` targeting `main`.
- **Permissions:** `contents: read` (least privilege).
- **Runner & Python Matrix:** `ubuntu-latest` across Python `["3.11", "3.12", "3.13", "3.14"]` (`requires-python = ">=3.11"` in `pyproject.toml`), with `fail-fast: false`.
- **Steps:**
  1. `actions/checkout@v4`
  2. `actions/setup-python@v5`
  3. `python -m pip install --upgrade pip && pip install -e ".[dev]"`
  4. `pytest -v` (100% offline mocked unit test suite)

## 2. What CI Deliberately Does Not Do

- Does **not** require Flagsmith credentials, API keys, or a live Flagsmith account.
- Does **not** run live Flagsmith API calls, production writes, or live mutation tests.
- Does **not** print secrets or environment variables.
- Does **not** include deployment, release publishing, coverage uploads, or extra badges.

## 3. Validation

- **Local install + test run:** `.\.venv\Scripts\python.exe -m pip install -e ".[dev]" --no-deps -q` and `.\.venv\Scripts\python.exe -m pytest -v` → **48 passed in 1.76s**.
- **Workflow syntax check:** No standalone `actionlint`/`yamllint` binary is installed locally; `.github/workflows/ci.yml` was inspected directly for valid YAML indentation, GitHub Actions v4/v5 action references, and least-privilege `contents: read` permissions. Remote GitHub Actions execution will be verified after pushing.
