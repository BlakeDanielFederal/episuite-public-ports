"""BIOWIN3/4 score → 7-point timeframe category mapping.

Per Boethling et al. 1994: each integer rank corresponds to a degradation
timeframe. Scores between integers map to mid-point categories.

  5 → hours
  4 → days
  3 → weeks
  2 → months
  1 → longer

Continuous regression scores are bucketed by rounding-to-nearest, with
mid-point labels for ambiguous ranges. The mapping below mirrors the
EPI Suite UI's textual output.
"""

from __future__ import annotations

# (lower_inclusive, upper_exclusive, label)
_BUCKETS: tuple[tuple[float, float, str], ...] = (
    (-float("inf"), 1.5, "longer than months"),
    (1.5, 2.5, "months"),
    (2.5, 3.5, "weeks"),
    (3.5, 4.5, "days"),
    (4.5, float("inf"), "hours to days"),
)


def score_to_category(score: float) -> str:
    """Map a continuous BIOWIN3/4 score to its discrete timeframe label."""
    for lower, upper, label in _BUCKETS:
        if lower <= score < upper:
            return label
    # Unreachable given the +inf upper bucket, but appease the type checker.
    raise ValueError(f"Unbucketed score: {score!r}")
