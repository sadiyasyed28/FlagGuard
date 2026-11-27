# Sample Release Safety Receipt (Sanitized)

Generated from disposable `FlagGuard Demo` (`56860`), feature `checkout_v2_3` (`307743`), read-only inspection (`attempted=False`).

| Field | Value |
|---|---|
| **Receipt Ref** | `audit_20261127T210450Z_checkout_v2_3.json` |
| **Flag / Env** | `checkout_v2_3` @ `production` |
| **Pre-Action State** | `{'enabled': False, 'value': '"control"', 'type': 'multivariate', 'variants': [{'key': 'one_click_checkout', 'value': 'one_click_checkout', 'weight': 50.0}]}` |
| **Verdict** | `REVIEW REQUIRED` |
| **Findings** | `Environment parity` (`WARN`), `Experiment and variant awareness` (`UNKNOWN`), `Release context` (`SKIP`), `Flag existence and state` (`PASS`) |
| **Recommended Action** | `flagsmith flag enable checkout_v2_3 -p 56860 -e <ENV_KEY:Production> --yes --json` |
| **Approval Status** | `NOT_REQUESTED (read-only)` |
| **Executed Action** | `NONE` |
| **Read-Back Verification** | `NOT_APPLICABLE` |
| **Rollback Info** | `flagsmith flag disable checkout_v2_3 -p 56860 -e <ENV_KEY:Production> --yes --json` |
| **Timestamp** | `2026-11-27T21:04:50Z` |

> Note: FlagGuard does not claim cryptographic signing or tamper-proof storage. All SDK keys and tokens are redacted before terminal output or JSON serialization.
