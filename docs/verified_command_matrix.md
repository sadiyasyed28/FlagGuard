# Flagsmith Verified Command Matrix

- **CLI version:** `flagsmith version v2.0.0` (`C:\Users\sadiy\.local\bin\flagsmith.exe`)
- **Flagsmith project:** `FlagGuard Demo` (Project ID: `56860`, Organisation ID: `42506`)
- **Environments:** `Development` (ID: `121650`, used as staging), `Production` (ID: `121651`)
- **Actual feature ID:** `checkout_v2_3` (Feature ID: `307743`, Type: `multivariate`)
- **Verification date:** 2026-11-28

> Note: All environment SDK keys are redacted as `<DEV_ENV_KEY>` and `<PROD_ENV_KEY>`. `checkout_v2_3` cannot be renamed via CLI (`flagsmith feature update` only supports `--description`, `--archive`, `--unarchive`), so `checkout_v2_3` is the canonical demo feature name. `"control"` is a reserved variant key in Flagsmith; it serves as the feature's `default_value` and receives the remaining percentage (`100 - sum(variant weights)` = 50% when `one_click_checkout` is 50%).

## Command & API Verification Matrix

| Operation | Exact command / API | Status | Sanitized sample response / Notes |
|---|---|---|---|
| Authenticate | `flagsmith auth status` | VERIFIED | Returns `Instance https://api.flagsmith.com`, `Organisations (<ORG_ID>)`, `Credential source keychain`. |
| List projects | `flagsmith project list --json` | VERIFIED | `[{"id": 56860, "name": "FlagGuard Demo", "organisation": 42506, ...}]` |
| List environments | `flagsmith environment list -p 56860 --json` | VERIFIED | `[{"id": 121650, "name": "Development", "api_key": "<DEV_ENV_KEY>"}, {"id": 121651, "name": "Production", "api_key": "<PROD_ENV_KEY>"}]` |
| Get flag in environment | `flagsmith flag get checkout_v2_3 -p 56860 -e <DEV_ENV_KEY> --json` | VERIFIED | `{"feature": "checkout_v2_3", "type": "multivariate", "enabled": true, "value": "control", "variants": [{"id": 38380, "value": "one_click_checkout", "weight": 50, "key": "one_click_checkout"}]}` |
| Read enabled state | `flagsmith flag get checkout_v2_3 -p 56860 -e <ENV_KEY> --jq "{feature, enabled}"` | VERIFIED | `{"enabled": true, "feature": "checkout_v2_3"}` |
| Read feature value | `flagsmith flag get checkout_v2_3 -p 56860 -e <ENV_KEY> --jq "{feature, value}"` | VERIFIED | `{"feature": "checkout_v2_3", "value": "control"}` |
| Read multivariate options | `flagsmith feature variant list checkout_v2_3 -p 56860 --json` | VERIFIED | `[{"id": 38380, "value": "one_click_checkout", "weight": 50, "key": "one_click_checkout"}]` (`control` is implicit default_value). |
| Read variant weights | `flagsmith flag get checkout_v2_3 -p 56860 -e <ENV_KEY> --jq "{feature, variants}"` | VERIFIED | `{"feature": "checkout_v2_3", "variants": [{"id": 38380, "key": "one_click_checkout", "value": "one_click_checkout", "weight": 50}]}` |
| Read experiment status / results | `flagsmith api "api/v1/environments/<ENV_KEY>/experiments/results/?feature=307743" --json` | VERIFIED (API fallback) | No dedicated CLI subcommand. API returns `{"feature": "307743", "variants": [], "statistics": {"p_value": 1.0, "significant": false, "chance_to_win": {}, "lift": "N/A", "winner": null, "recommendation": "No experiment data found", "sample_size_warning": null}}`. When `winner` is `null` / no experiment data, Check 3 reports `UNKNOWN`. |
| Enable flag | `flagsmith flag enable checkout_v2_3 -p 56860 -e <DEV_ENV_KEY> --yes --json` | VERIFIED | Requires `--yes` in non-interactive shells. Returns updated flag JSON with `"enabled": true`. |
| Update flag state/value | `flagsmith flag update checkout_v2_3 -p 56860 -e <DEV_ENV_KEY> --value control --yes --json` | VERIFIED | Returns updated flag JSON with `"value": "control"`. |
| Update multivariate weights | `flagsmith flag update checkout_v2_3 -p 56860 -e <DEV_ENV_KEY> --weight one_click_checkout=25 --yes --json` | VERIFIED | Returns updated flag JSON with `"weight": 25` (confirmed via read-back). |
| Disable flag (rollback) | `flagsmith flag disable checkout_v2_3 -p 56860 -e <DEV_ENV_KEY> --yes --json` | VERIFIED | Returns updated flag JSON with `"enabled": false` (confirmed via read-back). |
| JSON output | `--json` global flag on CLI commands | VERIFIED | Supported on `project`, `environment`, `feature`, `flag`, and `api` commands. |
| Filtered JSON output | `--jq "<expr>"` global flag on CLI commands | VERIFIED | e.g. `flagsmith flag get checkout_v2_3 -p 56860 -e <DEV_ENV_KEY> --jq "{feature, type, enabled, value}"` returns `{"enabled":true,"feature":"checkout_v2_3","type":"multivariate","value":"control"}`. |
| Rename feature | `flagsmith feature update` | UNAVAILABLE | `flagsmith feature update` only supports `--description`, `--archive`, `--unarchive`. Feature names are immutable after creation via CLI. |

## API Fallback & Experiment Limitations

1. **Experiment Status / Results:** The Flagsmith CLI v2.0.0 does not expose a dedicated `experiment` subcommand. The Admin API endpoint `GET /api/v1/environments/{environment_api_key}/experiments/results/?feature={feature_id}` (callable via `flagsmith api` or HTTP with `FLAGSMITH_API_KEY`) is verified. When no experiment metrics/events exist, Flagsmith returns `"recommendation": "No experiment data found"` and `"winner": null`. Per the PRD, FlagGuard will report `UNKNOWN` for experiment status/win probability in that case and fall back to multivariate configuration (`variants` and `weight`).
2. **Non-interactive Writes:** All CLI write commands (`flag enable`, `flag disable`, `flag update`) require `--yes` when invoked without a TTY, otherwise they exit with an error requesting `--yes`.
3. **Environment-Specific Feature State API:** `GET /api/v1/environments/{environment_api_key}/featurestates/?feature={feature_id}` is also verified as an API fallback for reading `enabled`, `feature_state_value`, and `multivariate_feature_state_values` (`percentage_allocation`).
