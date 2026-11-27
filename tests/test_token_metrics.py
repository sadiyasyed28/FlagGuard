"""Unit tests for flagguard.token_metrics."""

from flagguard.token_metrics import (
    compute_reduction_percent,
    estimate_tokens,
    measure_token_comparison,
)


def test_estimate_tokens_handles_empty_and_nonempty():
    assert estimate_tokens("") == 0
    assert estimate_tokens("a") == 1
    assert estimate_tokens("abcd") == 1
    assert estimate_tokens("abcdefgh") == 2


def test_compute_reduction_percent_edge_cases():
    assert compute_reduction_percent(0, 0) == 0.0
    assert compute_reduction_percent(0, 10) == 0.0
    assert compute_reduction_percent(100, 25) == 75.0
    assert compute_reduction_percent(100, 100) == 0.0


def test_measure_token_comparison_reproducible_and_honest():
    req = "Prepare checkout_v2_3 for production"
    unfiltered = "x" * 2400
    filtered = "y" * 512

    m1 = measure_token_comparison(req, unfiltered, filtered)
    m2 = measure_token_comparison(req, unfiltered, filtered)
    assert m1 == m2
    assert m1.is_estimate is True
    assert m1.actual_model_tokens is None
    assert m1.unfiltered_context_tokens == 600
    assert m1.filtered_context_tokens == 128
    assert m1.reduction_percent == 78.67
    assert m1.total_unfiltered_tokens == m1.request_tokens + m1.unfiltered_context_tokens
    assert m1.total_filtered_tokens == m1.request_tokens + m1.filtered_context_tokens

