# FlagGuard — Clean Setup & Reproducibility Validation

- **Validation Date (UTC):** 2026-11-27
- **Repository Revision:** `main` @ `4ce42f2`
- **Operating System / Shell:** Windows PowerShell
- **Python Version:** `Python 3.14.7`
- **Overall Status:** **PASS**

---

## 1. Distinction of Verification Types

| Check Type | Scope | Network / Flagsmith Dependency |
|---|---|---|
| **Fresh-clone test** | Clean `git clone` into an isolated temporary directory, new `.venv`, editable install, and full test run | None for `pytest` (offline mocked); requires authenticated Flagsmith CLI for live CLI check |
| **Normal local test** | Running `.\.venv\Scripts\python.exe -m pytest -q` inside an existing developer checkout | None (100% offline mocked Flagsmith responses) |
| **Live Flagsmith check** | Running `.\.venv\Scripts\flagguard.exe` against the disposable `FlagGuard Demo` project | Requires authenticated Flagsmith CLI (`flagsmith auth status`) |

---

## 2. Fresh-Clone Setup Steps (Windows PowerShell)

Executed from scratch in an isolated temporary directory (`<temp-dir>\flagguard_clean_test`, removed after validation):

```powershell
git clone https://github.com/sadiyasyed28/FlagGuard.git <temp-dir>\flagguard_clean_test
Set-Location <temp-dir>\flagguard_clean_test
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]" -q
```

- `git clone` (validated from local `main` @ `4ce42f2`): `exit 0`
- `python -m venv .venv` (`Python 3.14.7`): `exit 0`
- `pip install -e ".[dev]" -q`: `exit 0`

---

## 3. Clean-Clone Test & Live Read-Only CLI Verification

1. **Offline unit test suite (fresh clone):**
   ```powershell
   .\.venv\Scripts\python.exe -m pytest -q
   ```
   - **Result:** **48 passed in 1.79s** (`exit 0`)

2. **Installed CLI read-only check (live disposable project):**
   ```powershell
   .\.venv\Scripts\flagguard.exe "Prepare checkout_v2_3 for production" --project "FlagGuard Demo"
   ```
   - **Exit code:** `0`
   - **Observed verdict:** `REVIEW REQUIRED` (read-only; no writes executed)

---

## 4. Security & Hygiene Notes

- `reports/` remains gitignored (`reports/*`, `!reports/.gitkeep` in `.gitignore`) so generated audit JSON reports and local machine reports are never committed.
- No `.env`, API keys, SDK keys, or private machine paths are included in this report.
