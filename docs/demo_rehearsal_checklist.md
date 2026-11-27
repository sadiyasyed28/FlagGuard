# FlagGuard Demo Rehearsal Checklist

## Pre-Demo Known State (`FlagGuard Demo` / Project `56860`)

- `flagsmith auth status` is logged in.
- `Development` (`121650`): `checkout_v2_3` `enabled: true`, `value: "control"`, `one_click_checkout` weight `50`.
- `Production` (`121651`): `checkout_v2_3` `enabled: false`, `value: "\"control\""`, `one_click_checkout` weight `50`.
- `My first project` is untouched.

## Rehearsal Steps

- [ ] **Unit tests:** `.\.venv\Scripts\python.exe -m pytest -v` (39/39 passing)
- [ ] **Run 1 (BLOCKED):** `.\.venv\Scripts\flagguard.exe "Prepare nonexistent_flag for production" --project 56860` → exit `1`, `BLOCKED` after Check 1.
- [ ] **Read-only Audit:** `.\.venv\Scripts\flagguard.exe "Audit checkout_v2_3 in production" --project 56860 --json` → exit `0`, `REVIEW REQUIRED`.
- [ ] **Rejected Approval:** `"no" | .\.venv\Scripts\flagguard.exe "Prepare checkout_v2_3 for production" --project 56860 --apply` → `Approval: REJECTED`, `attempted=False`.
- [ ] **Approved Write + Read-Back (in disposable `Development`):**
  - Disable: `"checkout_v2_3 Development" | .\.venv\Scripts\flagguard.exe "Prepare a rollback for checkout_v2_3 in development" --project 56860 --apply` → `verified=True`.
  - Restore: `"checkout_v2_3 Development" | .\.venv\Scripts\flagguard.exe "Prepare checkout_v2_3 for development" --project 56860 --apply` → `verified=True`.
- [ ] **Confirm clean state:** `Production` remains `enabled=false`, `Development` restored to `enabled=true`.

