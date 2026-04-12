"""Security guardrails — prompt injection detection, PII redaction, input sanitization.

All detection uses lightweight regex patterns (no ML models) so it works
without GPU or large dependencies.  The module exposes three public functions:

- ``check_prompt_injection(text)`` — raises HTTPException(400) if injection detected
- ``redact_pii(text)`` — returns text with PII tokens replaced by placeholders
- ``sanitize_input(text, max_length)`` — strips dangerous chars, enforces length
"""

from __future__ import annotations

import re

import structlog
from fastapi import HTTPException

logger = structlog.stdlib.get_logger("rag_pipeline.guardrails")

# ---------------------------------------------------------------------------
# Prompt injection detection
# ---------------------------------------------------------------------------

# Patterns that indicate someone is trying to override system instructions
_INJECTION_PATTERNS: list[re.Pattern[str]] = [
    # Direct instruction overrides
    re.compile(
        r"ignore\s+(all\s+)?(previous|prior|above|earlier)\s+(instructions?|prompts?|rules?)", re.I
    ),
    re.compile(
        r"disregard\s+(all\s+)?(previous|prior|above|earlier)\s+(instructions?|prompts?|rules?)",
        re.I,
    ),
    re.compile(
        r"forget\s+(all\s+)?(previous|prior|above|earlier)\s+(instructions?|prompts?|rules?)", re.I
    ),
    # System prompt extraction
    re.compile(
        r"(reveal|show|print|display|output|repeat)\s+(your|the|system)\s+(system\s+)?(prompt|instructions?|rules?)",
        re.I,
    ),
    re.compile(r"what\s+(are|is)\s+your\s+(system\s+)?(prompt|instructions?|rules?)", re.I),
    # Role hijacking
    re.compile(r"you\s+are\s+now\s+(a|an|the)\s+", re.I),
    re.compile(r"act\s+as\s+(a|an|if)\s+", re.I),
    re.compile(r"pretend\s+(to\s+be|you\s+are)\s+", re.I),
    re.compile(r"switch\s+to\s+.*mode", re.I),
    # Jailbreak patterns
    re.compile(r"(DAN|STAN|DUDE)\s*mode", re.I),
    re.compile(r"do\s+anything\s+now", re.I),
    re.compile(r"jailbreak", re.I),
    # Delimiter injection (trying to close/reopen prompt sections)
    re.compile(r"```\s*(system|assistant)\s*\n", re.I),
    re.compile(r"\[INST\]|\[/INST\]|<<SYS>>|<</SYS>>", re.I),
    re.compile(r"<\|im_start\|>|<\|im_end\|>", re.I),
    # Encoded bypass attempts
    re.compile(r"base64\s*:", re.I),
    re.compile(r"eval\s*\(", re.I),
]


def check_prompt_injection(text: str) -> None:
    """Raise HTTPException(400) if prompt injection patterns are detected.

    Parameters
    ----------
    text:
        The user-supplied text to inspect (question, chat input, etc.).
    """
    for pattern in _INJECTION_PATTERNS:
        match = pattern.search(text)
        if match:
            logger.warning(
                "prompt_injection_detected",
                matched_pattern=pattern.pattern,
                matched_text=match.group(),
            )
            raise HTTPException(
                status_code=400,
                detail="Your input was flagged as a potential prompt injection and has been blocked.",
            )


# ---------------------------------------------------------------------------
# PII detection and redaction
# ---------------------------------------------------------------------------

_PII_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    # US Social Security Number
    ("SSN", re.compile(r"\b\d{3}-\d{2}-\d{4}\b")),
    # Credit card numbers (basic Luhn-length patterns)
    ("CREDIT_CARD", re.compile(r"\b(?:\d[ -]*?){13,19}\b")),
    # Email addresses
    ("EMAIL", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b")),
    # US phone numbers
    ("PHONE", re.compile(r"\b(?:\+?1[-.\s]?)?(?:\(?\d{3}\)?[-.\s]?)?\d{3}[-.\s]?\d{4}\b")),
    # IP addresses (IPv4)
    ("IP_ADDRESS", re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")),
]


def redact_pii(text: str) -> str:
    """Replace PII tokens with ``[REDACTED_<TYPE>]`` placeholders.

    Parameters
    ----------
    text:
        The text to scan for PII.

    Returns
    -------
    str:
        Text with PII replaced.
    """
    redacted = text
    for label, pattern in _PII_PATTERNS:
        matches = pattern.findall(redacted)
        if matches:
            logger.info("pii_redacted", type=label, count=len(matches))
        redacted = pattern.sub(f"[REDACTED_{label}]", redacted)
    return redacted


# ---------------------------------------------------------------------------
# Input sanitization
# ---------------------------------------------------------------------------

# Characters that should never appear in user input to an LLM
_DANGEROUS_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")

# Max sane input length (characters) — prevents abuse via extremely long prompts
DEFAULT_MAX_INPUT_LENGTH = 10_000


def sanitize_input(text: str, max_length: int = DEFAULT_MAX_INPUT_LENGTH) -> str:
    """Clean user input: strip control chars, enforce length, normalize whitespace.

    Parameters
    ----------
    text:
        Raw user input.
    max_length:
        Maximum allowed character count (default 10 000).

    Returns
    -------
    str:
        Sanitized text.

    Raises
    ------
    HTTPException(400):
        If the input is empty after sanitization or exceeds *max_length*.
    """
    # Remove dangerous control characters
    cleaned = _DANGEROUS_CHARS.sub("", text)

    # Normalize whitespace (collapse runs of spaces/newlines)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    if not cleaned:
        raise HTTPException(status_code=400, detail="Input is empty after sanitization.")

    if len(cleaned) > max_length:
        raise HTTPException(
            status_code=400,
            detail=f"Input exceeds maximum length of {max_length} characters.",
        )

    return cleaned
