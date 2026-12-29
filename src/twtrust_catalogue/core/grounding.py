"""Evidence gate: the only path by which a model-supplied value reaches a report.

A proposed value is accepted when

1. the *evidence* span occurs in the file's own text, and
2. the *value* occurs either inside that evidence span or in the file text,

both compared after normalisation (case, whitespace and punctuation
insensitive). Anything else is discarded, and AC-10..13 turn the missing field
into ``Not determined`` plus a warning.

This is what keeps an LLM-first extraction compatible with a specification that
only allows statically available values.
"""

from __future__ import annotations

import re

from . import messages as m

_WHITESPACE = re.compile(r"\s+")
_NON_ALNUM = re.compile(r"[^0-9a-z]+")
_SECRET_ASSIGNMENT = re.compile(
    r"(?i)\b(api[_-]?key|secret|password|passwd|token|bearer)\b\s*[:=]\s*\S{8,}"
)

MAX_VALUE_CHARS = 2000
MAX_EVIDENCE_CHARS = 4000


def collapse(text: str) -> str:
    """Single-line, trimmed."""
    return _WHITESPACE.sub(" ", text).strip()


def normalise(text: str) -> str:
    return _NON_ALNUM.sub("", text.casefold())


def _looks_secret(value: str) -> bool:
    return bool(_SECRET_ASSIGNMENT.search(value))


def gate(value: str | None, evidence: str | None, text: str) -> str | None:
    """Return the accepted value, or ``None`` when it cannot be grounded."""
    if not value or not evidence:
        return None
    value = collapse(value)
    evidence = collapse(evidence)
    if not value or len(value) > MAX_VALUE_CHARS:
        return None
    if len(evidence) > MAX_EVIDENCE_CHARS:
        evidence = evidence[:MAX_EVIDENCE_CHARS]
    if _looks_secret(value):
        return None

    haystack = normalise(text)
    needle = normalise(evidence)
    if not needle or needle not in haystack:
        return None

    value_norm = normalise(value)
    if not value_norm:
        return None
    if value_norm in normalise(evidence) or value_norm in haystack:
        return value
    return None


def placeholder(attribute: str) -> str:
    """The literal recorded when a field cannot be grounded (AC-10..13)."""
    return m.NOT_DETERMINED
