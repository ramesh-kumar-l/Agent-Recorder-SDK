"""Built-in value detectors for sensitive data.

Each detector finds sensitive substrings inside a string value. They are
intentionally conservative (precision over recall) so we do not corrupt benign
text; field-name rules in the redactor catch the high-risk keys outright.
See project-memory-bank/10-security-model.md.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from re import Pattern

# Field names whose *entire value* is always redacted, regardless of content.
DEFAULT_SENSITIVE_FIELDS: frozenset[str] = frozenset(
    {
        "password",
        "passwd",
        "secret",
        "api_key",
        "apikey",
        "authorization",
        "auth",
        "token",
        "access_token",
        "refresh_token",
        "private_key",
        "client_secret",
        "ssn",
    }
)


@dataclass(frozen=True, slots=True)
class Detector:
    """A named regex that matches a category of sensitive substring."""

    name: str
    pattern: Pattern[str]


_EMAIL = Detector("email", re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"))
# Long opaque secrets: sk-..., ghp_..., AKIA..., bearer tokens, JWTs.
_API_KEY = Detector(
    "api_key",
    re.compile(
        r"\b(?:sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|"
        r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,})\b"
    ),
)
_CREDIT_CARD = Detector(
    "credit_card", re.compile(r"\b(?:\d[ -]?){13,19}\b")
)
_PHONE = Detector(
    "phone", re.compile(r"\b\+?\d{1,3}[ -]?\(?\d{2,4}\)?[ -]?\d{3,4}[ -]?\d{3,4}\b")
)

ALL_DETECTORS: dict[str, Detector] = {
    d.name: d for d in (_EMAIL, _API_KEY, _CREDIT_CARD, _PHONE)
}

# Detectors enabled when the user does not specify their own set.
DEFAULT_DETECTOR_NAMES: frozenset[str] = frozenset({"email", "api_key"})
