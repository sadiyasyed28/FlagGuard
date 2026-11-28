# FlagGuard Demo Rehearsal & Safety Checklist

## 1. Pre-Recording State Snapshot (Verified Against `FlagGuard Demo` / `56860`)

Before recording, verify the exact starting state (read-only):

- **Repository:** `main` branch, `.\.venv\Scripts\python.exe -m pytest -q` passes (`48 passed`).
- **Flagsmith Auth:** `flagsmith auth status` is logged in (keychain; no `.env` printed).
- **Disposable Project Only:** `FlagGuard Demo` (`56860`). Never use `My first project` or any real customer project.
- **Expected `Development` (`121650`) State:**
  `{"enabled": true, "feature": "checkout_v2_3", "type": "multivariate", "value": "control", "variants": [{"id": 38380, "key": "one_click_checkout", "value": "one_click_checkout", "weight": 50}]}`
- **Expected `Production` (`121651`) State:**
  `{"enabled": false, "feature": "checkout_v2_3", "type": "multivariate", "value": "\"control\"", "variants": [{"id": 38380, "key": "one_click_checkout", "value": "one_click_checkout", "weight": 50}]}`

### Stop Condition
**STOP recording immediately** if:
- `Development` `enabled` is not `true` or `Production` `enabled` is not `false`.
- Any command targets `Production` with `--apply` (never write to `Production` during recording).
- Any API key or SDK key appears in terminal output.

---

## 2. Rehearsal Sequence (PowerShell)

1. **BLOCKED Run (`exit 1`):**
   ```powershell
   .\.venv\Scripts\flagguard.exe "Prepare nonexistent_flag for production" --project 56860
   ```
2. **Read-Only Inspection (`exit 0`, `REVIEW REQUIRED`):**
   ```powershell
   .\.venv\Scripts\flagguard.exe "Prepare checkout_v2_3 for production" --project 56860
   ```
3. **Approved Write + Read-Back in Disposable `Development` (`exit 0`, `Read-Back: VERIFIED`):**
   ```powershell
   .\.venv\Scripts\flagguard.exe "Prepare a rollback for checkout_v2_3 in development" --project 56860 --apply
   ```
   Type `checkout_v2_3 Development` at the approval prompt.
4. **Restore `Development` (`exit 0`, `Read-Back: VERIFIED`):**
   ```powershell
   "checkout_v2_3 Development" | .\.venv\Scripts\flagguard.exe "Prepare checkout_v2_3 for development" --project 56860 --apply
   ```

---

## 3. Post-Recording Restoration Check

Confirm `Development` is back to `enabled: true` and `Production` remains `enabled: false`:
```powershell
.\.venv\Scripts\flagguard.exe "Compare development and production for checkout_v2_3" --project 56860
```
Expected: `Environment parity` (`WARN`) confirms `Development` `enabled=True` and `Production` `enabled=False`.
