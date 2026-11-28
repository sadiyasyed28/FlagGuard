"""Deterministic natural-language request parser for FlagGuard."""

from __future__ import annotations

import re
from enum import Enum

from pydantic import BaseModel, Field


class OperationType(str, Enum):
    PREPARE_RELEASE = "prepare_release"
    AUDIT = "audit"
    COMPARE = "compare"
    PREPARE_ROLLBACK = "prepare_rollback"


class ParsedRequest(BaseModel):
    raw_request: str
    flag: str | None = None
    target_environment: str | None = None
    source_environment: str | None = None
    operation: OperationType | None = None
    read_only: bool = True
    needs_clarification: bool = False
    clarification_question: str | None = None
    release_context: list[str] = Field(default_factory=list)


_FLAG_TOKEN = r"[a-zA-Z][a-zA-Z0-9_-]*"
_ENV_TOKEN = r"[a-zA-Z][a-zA-Z0-9_-]*"

_PREPARE_RE = re.compile(
    rf"^(?:please\s+)?prepare\s+(?:flag\s+)?(?P<flag>{_FLAG_TOKEN})\s+"
    rf"(?:for|to)\s+(?P<target>{_ENV_TOKEN})"
    rf"(?:\s+(?:from|comparing\s+with)\s+(?P<source>{_ENV_TOKEN}))?$",
    re.IGNORECASE,
)

_AUDIT_RE = re.compile(
    rf"^(?:please\s+)?audit\s+(?:flag\s+)?(?P<flag>{_FLAG_TOKEN})\s+"
    rf"(?:in|on|for)\s+(?P<target>{_ENV_TOKEN})$",
    re.IGNORECASE,
)

_COMPARE_RE = re.compile(
    rf"^(?:please\s+)?compare\s+(?P<source>{_ENV_TOKEN})\s+"
    rf"(?:and|vs\.?|versus|to|with)\s+(?P<target>{_ENV_TOKEN})\s+"
    rf"(?:for|on)\s+(?:flag\s+)?(?P<flag>{_FLAG_TOKEN})$",
    re.IGNORECASE,
)

_ROLLBACK_RE = re.compile(
    rf"^(?:please\s+)?(?:prepare\s+(?:a\s+)?)?rollback\s+"
    rf"(?:for\s+)?(?:flag\s+)?(?P<flag>{_FLAG_TOKEN})"
    rf"(?:\s+(?:in|on|for|from)\s+(?P<target>{_ENV_TOKEN}))?$",
    re.IGNORECASE,
)

EXAMPLE_REQUESTS: tuple[str, ...] = (
    "Prepare checkout_v2_3 for production",
    "Audit checkout_v2_3 in production",
    "Compare development and production for checkout_v2_3",
    "Prepare a rollback for checkout_v2_3",
)

_PREPARE_FLAG_ONLY_RE = re.compile(
    rf"^(?:please\s+)?prepare\s+(?:flag\s+)?(?P<flag>{_FLAG_TOKEN})$",
    re.IGNORECASE,
)
_PREPARE_ENV_ONLY_RE = re.compile(
    rf"^(?:please\s+)?prepare\s+(?:for|to)\s+(?P<target>{_ENV_TOKEN})$",
    re.IGNORECASE,
)
_AUDIT_FLAG_ONLY_RE = re.compile(
    rf"^(?:please\s+)?audit\s+(?:flag\s+)?(?P<flag>{_FLAG_TOKEN})$",
    re.IGNORECASE,
)
_AUDIT_ENV_ONLY_RE = re.compile(
    rf"^(?:please\s+)?audit\s+(?:in|on|for)\s+(?P<target>{_ENV_TOKEN})$",
    re.IGNORECASE,
)
_COMPARE_ONE_ENV_FLAG_RE = re.compile(
    rf"^(?:please\s+)?compare\s+(?P<source>{_ENV_TOKEN})\s+(?:for|on)\s+(?:flag\s+)?(?P<flag>{_FLAG_TOKEN})$",
    re.IGNORECASE,
)
_COMPARE_ENVS_ONLY_RE = re.compile(
    rf"^(?:please\s+)?compare\s+(?P<source>{_ENV_TOKEN})\s+(?:and|vs\.?|versus|to|with)\s+(?P<target>{_ENV_TOKEN})$",
    re.IGNORECASE,
)


def parse_request(
    raw_request: str,
    release_context: list[str] | None = None,
) -> ParsedRequest:
    """Parse a supported plain-English release-safety request into structured fields.

    Never treats a request as permission to write; asks for clarification on
    ambiguous or incomplete inputs rather than guessing.
    """
    cleaned = raw_request.strip().rstrip(".!?").strip()
    cleaned = re.sub(r"[`\"']", "", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned)
    ctx = list(release_context or [])

    if not cleaned:
        return ParsedRequest(
            raw_request=raw_request,
            read_only=True,
            needs_clarification=True,
            clarification_question=(
                "Please specify the flag, environment, and action "
                "(e.g., 'Prepare checkout_v2_3 for production')."
            ),
            release_context=ctx,
        )

    if match := _COMPARE_RE.match(cleaned):
        return ParsedRequest(
            raw_request=raw_request,
            flag=match.group("flag"),
            source_environment=match.group("source").lower(),
            target_environment=match.group("target").lower(),
            operation=OperationType.COMPARE,
            read_only=True,
            needs_clarification=False,
            release_context=ctx,
        )

    if match := _AUDIT_RE.match(cleaned):
        return ParsedRequest(
            raw_request=raw_request,
            flag=match.group("flag"),
            target_environment=match.group("target").lower(),
            operation=OperationType.AUDIT,
            read_only=True,
            needs_clarification=False,
            release_context=ctx,
        )

    if match := _ROLLBACK_RE.match(cleaned):
        target_env = match.group("target").lower() if match.group("target") else "production"
        return ParsedRequest(
            raw_request=raw_request,
            flag=match.group("flag"),
            target_environment=target_env,
            operation=OperationType.PREPARE_ROLLBACK,
            read_only=False,
            needs_clarification=False,
            release_context=ctx,
        )

    if match := _PREPARE_RE.match(cleaned):
        source_env = match.group("source").lower() if match.group("source") else "staging"
        return ParsedRequest(
            raw_request=raw_request,
            flag=match.group("flag"),
            target_environment=match.group("target").lower(),
            source_environment=source_env,
            operation=OperationType.PREPARE_RELEASE,
            read_only=False,
            needs_clarification=False,
            release_context=ctx,
        )

    lower = cleaned.lower()
    if match := _COMPARE_ONE_ENV_FLAG_RE.match(cleaned):
        src = match.group("source").lower()
        flg = match.group("flag")
        question = (
            f"Which second environment should I compare '{src}' with for '{flg}' "
            f"(e.g., 'Compare {src} and production for {flg}')?"
        )
    elif match := _COMPARE_ENVS_ONLY_RE.match(cleaned):
        src = match.group("source").lower()
        tgt = match.group("target").lower()
        question = (
            f"Which flag should I compare between '{src}' and '{tgt}' "
            f"(e.g., 'Compare {src} and {tgt} for checkout_v2_3')?"
        )
    elif "compare" in lower:
        question = "Which two environments and flag should I compare (e.g., 'Compare development and production for checkout_v2_3')?"
    elif match := _AUDIT_FLAG_ONLY_RE.match(cleaned):
        flg = match.group("flag")
        question = f"Which environment should I audit '{flg}' in (e.g., 'Audit {flg} in production')?"
    elif match := _AUDIT_ENV_ONLY_RE.match(cleaned):
        tgt = match.group("target").lower()
        question = f"Which flag should I audit in '{tgt}' (e.g., 'Audit checkout_v2_3 in {tgt}')?"
    elif "audit" in lower:
        question = "Which flag and environment should I audit (e.g., 'Audit checkout_v2_3 in production')?"
    elif "rollback" in lower:
        question = "Which flag should I prepare a rollback for (e.g., 'Prepare a rollback for checkout_v2_3')?"
    elif match := _PREPARE_FLAG_ONLY_RE.match(cleaned):
        flg = match.group("flag")
        question = f"Which target environment should I prepare '{flg}' for (e.g., 'Prepare {flg} for production')?"
    elif match := _PREPARE_ENV_ONLY_RE.match(cleaned):
        tgt = match.group("target").lower()
        question = f"Which flag should I prepare for '{tgt}' (e.g., 'Prepare checkout_v2_3 for {tgt}')?"
    elif "prepare" in lower:
        question = "Which flag and target environment should I prepare (e.g., 'Prepare checkout_v2_3 for production')?"
    else:
        question = (
            "I didn't recognize that request. Choose a supported release check or try one of the examples below."
        )

    return ParsedRequest(
        raw_request=raw_request,
        read_only=True,
        needs_clarification=True,
        clarification_question=question,
        release_context=ctx,
    )

