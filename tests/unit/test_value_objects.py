"""Value object invariants: token math, cost addition, immutability."""

from __future__ import annotations

import dataclasses

import pytest

from agent_recorder.domain.value_objects import Cost, Status, TokenUsage


def test_token_total_defaults_to_sum() -> None:
    assert TokenUsage(prompt=10, completion=5).total == 15


def test_token_explicit_total_preserved() -> None:
    assert TokenUsage(prompt=10, completion=5, total=99).total == 99


def test_token_addition() -> None:
    total = TokenUsage(10, 5) + TokenUsage(1, 2)
    assert (total.prompt, total.completion, total.total) == (11, 7, 18)


def test_negative_tokens_rejected() -> None:
    with pytest.raises(ValueError):
        TokenUsage(prompt=-1)


def test_cost_addition_same_currency() -> None:
    total = Cost(1.0, "USD", "provider") + Cost(2.0, "USD", "provider")
    assert total.amount == 3.0 and total.source == "provider"


def test_cost_addition_mixed_source_marked() -> None:
    total = Cost(1.0, "USD", "provider") + Cost(2.0, "USD", "estimated")
    assert total.source == "mixed"


def test_cost_addition_mixed_currency_rejected() -> None:
    with pytest.raises(ValueError):
        Cost(1.0, "USD") + Cost(1.0, "EUR")


def test_value_objects_are_frozen() -> None:
    usage = TokenUsage(1, 1)
    with pytest.raises(dataclasses.FrozenInstanceError):
        usage.prompt = 5  # type: ignore[misc]


def test_status_is_str_enum() -> None:
    assert Status.OK == "ok"
