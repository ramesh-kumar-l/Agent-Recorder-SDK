"""Immutable value objects shared across the domain.

All are frozen dataclasses / enums: equal by value, hashable, and safe to share.
See project-memory-bank/05-domain-model.md.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Status(str, Enum):
    """Terminal status of a trace or span."""

    OK = "ok"
    ERROR = "error"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"


class RedactionStrategy(str, Enum):
    """How a sensitive field was neutralised before persistence."""

    DROP = "drop"
    MASK = "mask"
    HASH = "hash"
    TOKENIZE = "tokenize"


@dataclass(frozen=True, slots=True)
class TokenUsage:
    """LLM token accounting. ``total`` defaults to prompt + completion."""

    prompt: int = 0
    completion: int = 0
    total: int = 0

    def __post_init__(self) -> None:
        if self.total == 0 and (self.prompt or self.completion):
            object.__setattr__(self, "total", self.prompt + self.completion)
        if self.prompt < 0 or self.completion < 0 or self.total < 0:
            raise ValueError("token counts must be non-negative")

    def __add__(self, other: TokenUsage) -> TokenUsage:
        return TokenUsage(
            prompt=self.prompt + other.prompt,
            completion=self.completion + other.completion,
            total=self.total + other.total,
        )


@dataclass(frozen=True, slots=True)
class Cost:
    """Monetary cost of an operation, with provenance of the figure."""

    amount: float = 0.0
    currency: str = "USD"
    source: str = "unknown"  # e.g. "provider", "estimated", "pricing-table"

    def __add__(self, other: Cost) -> Cost:
        if self.currency != other.currency:
            raise ValueError(
                f"cannot add costs in different currencies: "
                f"{self.currency} + {other.currency}"
            )
        source = self.source if self.source == other.source else "mixed"
        return Cost(self.amount + other.amount, self.currency, source)


@dataclass(frozen=True, slots=True)
class ErrorInfo:
    """Captured exception detail attached to a failed span/trace."""

    type: str
    message: str
    stack: str | None = None


@dataclass(frozen=True, slots=True)
class Redaction:
    """An auditable record that a field was redacted before persistence."""

    field_path: str
    strategy: RedactionStrategy
    reason: str
