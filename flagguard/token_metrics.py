"""Token and payload measurement utilities for FlagGuard.

Clearly separates estimated CLI/context payload tokens from actual LLM provider
token usage (PRD Section 12).
"""

from __future__ import annotations

import math

from pydantic import BaseModel


def estimate_tokens(text: str) -> int:
    """Estimate token count using the standard ~4 characters/token heuristic.

    Returns 0 for empty strings and at least 1 token for any non-empty string.
    Always labelled as an estimate (`is_estimate=True`) unless a real model
    tokenizer/provider usage count is supplied.
    """
    if not text:
        return 0
    return max(1, math.ceil(len(text) / 4))


def compute_reduction_percent(unfiltered_tokens: int, filtered_tokens: int) -> float:
    """Compute ((unfiltered - filtered) / unfiltered) * 100 safely."""
    if unfiltered_tokens <= 0:
        return 0.0
    return round(((unfiltered_tokens - filtered_tokens) / unfiltered_tokens) * 100.0, 2)


class TokenComparison(BaseModel):
    request_tokens: int
    unfiltered_context_tokens: int
    filtered_context_tokens: int
    total_unfiltered_tokens: int
    total_filtered_tokens: int
    reduction_percent: float
    unfiltered_bytes: int
    filtered_bytes: int
    is_estimate: bool = True
    tokenizer_method: str = "char_div_4_estimate"
    actual_model_tokens: int | None = None
    model_tokens_note: str = (
        "Not available: FlagGuard deterministic CLI path did not invoke a hosted LLM provider."
    )


def measure_token_comparison(
    request_text: str,
    unfiltered_context: str,
    filtered_context: str,
    actual_model_tokens: int | None = None,
    model_tokens_note: str | None = None,
) -> TokenComparison:
    """Measure and compare unfiltered vs filtered context tokens for the same request."""
    req_toks = estimate_tokens(request_text)
    unfiltered_ctx_toks = estimate_tokens(unfiltered_context)
    filtered_ctx_toks = estimate_tokens(filtered_context)

    total_unfiltered = req_toks + unfiltered_ctx_toks
    total_filtered = req_toks + filtered_ctx_toks

    return TokenComparison(
        request_tokens=req_toks,
        unfiltered_context_tokens=unfiltered_ctx_toks,
        filtered_context_tokens=filtered_ctx_toks,
        total_unfiltered_tokens=total_unfiltered,
        total_filtered_tokens=total_filtered,
        reduction_percent=compute_reduction_percent(unfiltered_ctx_toks, filtered_ctx_toks),
        unfiltered_bytes=len(unfiltered_context.encode("utf-8")),
        filtered_bytes=len(filtered_context.encode("utf-8")),
        is_estimate=True,
        tokenizer_method="char_div_4_estimate",
        actual_model_tokens=actual_model_tokens,
        model_tokens_note=model_tokens_note
        or (
            "Actual model tokens reported by provider."
            if actual_model_tokens is not None
            else "Not available: FlagGuard deterministic CLI path did not invoke a hosted LLM provider."
        ),
    )

