"""Boundary tests for the BIOWIN score → timeframe-category mapping."""

from __future__ import annotations

import pytest

from episuite_ports.biowin.categories import score_to_category


@pytest.mark.parametrize(
    ("score", "expected"),
    [
        (-0.5, "longer than months"),
        (1.49, "longer than months"),
        (1.5, "months"),
        (2.0, "months"),
        (2.49, "months"),
        (2.5, "weeks"),
        (3.0, "weeks"),
        (3.49, "weeks"),
        (3.5, "days"),
        (4.0, "days"),
        (4.49, "days"),
        (4.5, "hours to days"),
        (6.0, "hours to days"),
    ],
)
def test_score_buckets(score: float, expected: str) -> None:
    assert score_to_category(score) == expected
