# FlagGuard Demo Shot List (~2:30 Total)

| Shot | Time | Duration | Visual / Motion Layer | Terminal Command / On-Screen Text | Purpose |
|---|---|---|---|---|---|
| 1 | 0:00–0:15 | 15s | 2D purple/lilac card; animated toggle (`DEV ON` / `PROD OFF`) + lime geometric check icons | *"Feature flags ship fast. Manual pre-release checks are scattered."* → **FlagGuard** | Frame the release-risk problem concisely |
| 2 | 0:15–0:35 | 20s | Authentic PowerShell capture + lime callout box on `Overall Verdict: BLOCKED` | `.\.venv\Scripts\flagguard.exe "Prepare nonexistent_flag for production" --project 56860` | Show Check 1 `FAIL`, early stop, `exit 1` |
| 3 | 0:35–1:15 | 40s | Authentic PowerShell capture; sequential lime highlights on `REVIEW REQUIRED`, `Findings`, and `Release Safety Receipt` | `.\.venv\Scripts\flagguard.exe "Prepare checkout_v2_3 for production" --project 56860` | Show real `Development` vs `Production` state, honest `UNKNOWN` experiment, read-only receipt |
| 4 | 1:15–1:45 | 30s | Authentic PowerShell capture; highlight `Human Approval Required` panel, typed `checkout_v2_3 Development`, and `Read-Back: VERIFIED` | `.\.venv\Scripts\flagguard.exe "Prepare a rollback for checkout_v2_3 in development" --project 56860 --apply` | Demonstrate typed approval gate, disposable write, and read-back verification |
| 5 | 1:45–2:00 | 15s | Authentic PowerShell capture; highlight `Read-Back: VERIFIED` | `"checkout_v2_3 Development" \| .\.venv\Scripts\flagguard.exe "Prepare checkout_v2_3 for development" --project 56860 --apply` | Show clean restoration of `Development` state |
| 6 | 2:00–2:20 | 20s | Split 2D card: `SKILL.md` snippet (left) + honest metrics card (right) | Antigravity skill validation; `5 → 1` commands (`14.659s` vs `5.833s` scripted); `77.91%` character-based payload estimate | Present Track 04 skill and honest benchmark/token caveats |
| 7 | 2:20–2:30 | 10s | 2D closing card: lime shield outline locking a toggle | **FlagGuard** — *"Guard the flag. Keep the human in charge."* | Memorable closing message |
