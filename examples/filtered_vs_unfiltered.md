# Filtered vs. Unfiltered Context Comparison

**Request:** `Prepare checkout_v2_3 for production`
**Project:** `FlagGuard Demo` (`56860`)
**Measurement source:** `examples/token_measurement.json`
**Tokenizer / Method:** `char_div_4_estimate` (`is_estimate: true`). Actual hosted LLM provider tokens are `null` (`Not available: FlagGuard deterministic CLI path did not invoke a hosted LLM provider.`).

## Comparison Summary

| Metric | Unfiltered (`--json`) | Filtered (`--jq`) | Reduction |
|---|---:|---:|---:|
| Request tokens (est.) | 9 | 9 | — |
| Context payload bytes | 2,297 B | 506 B | 77.97% |
| Context payload tokens (est.) | 575 | 127 | **77.91%** |
| Total prompt + context tokens (est.) | 584 | 136 | — |

## What Was Removed and Why

For the exact same 4 Flagsmith calls (`environment list`, `flag get` in `Production`, `flag get` in `Development`, and `experiments/results/`):

1. **`environment list`:** Filtered with `--jq ".[] | {id, name}"` instead of full `--json`, removing 14 unused environment metadata fields (`uuid`, `description`, `minimum_change_request_approvals`, `allow_client_traits`, `banner_text`, `banner_colour`, `use_mv_v2_evaluation`, `use_identity_composite_key_for_hashing`, `hide_sensitive_data`, `use_v2_feature_versioning`, `use_identity_overrides_in_local_eval`, `is_creating`, `metadata`, and raw `api_key` from context).
2. **`flag get` (Production & Development):** Filtered with `--jq "{feature, type, enabled, value, variants}"`, removing `description`, `segment_overrides`, `identity_overrides`, `code_references`, and `lifecycle_stage` when not needed for parity.
3. **`experiments/results/`:** Filtered with `--jq "{feature, winner: .statistics.winner, recommendation: .statistics.recommendation}"`, removing empty `variants`, `p_value`, `chance_to_win`, `lift`, and `sample_size_warning` boilerplate when no experiment data is present.

