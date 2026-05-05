"""Reference-set regression tests for BIOWIN3/4 predictions.

Tolerances:
  - score: ±0.05 (matches ifsqsar's round_digits=2 precision)
  - category: exact string match
"""

from __future__ import annotations

import csv
import math
from pathlib import Path

import pytest

from episuite_ports.biowin import predict
from episuite_ports.biowin.biowin34 import MODEL_VERSION

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "biowin34_reference.csv"
TOL = 0.05


def _load_fixture() -> list[dict[str, str]]:
    with FIXTURE.open(newline="") as f:
        return list(csv.DictReader(f))


_FIXTURE_ROWS = _load_fixture()


@pytest.mark.parametrize("row", _FIXTURE_ROWS, ids=[r["name"] for r in _FIXTURE_ROWS])
def test_reference_compound(row: dict[str, str]) -> None:
    smiles = row["smiles"]
    b3_expected = float(row["b3_expected"])
    b4_expected = float(row["b4_expected"])
    b3_cat_expected = row["b3_category"]
    b4_cat_expected = row["b4_category"]

    pred = predict(smiles)

    assert math.isclose(pred.b3_score, b3_expected, abs_tol=TOL), (
        f"{row['name']}: B3 {pred.b3_score:.4f} ≠ expected {b3_expected:.2f}"
    )
    assert math.isclose(pred.b4_score, b4_expected, abs_tol=TOL), (
        f"{row['name']}: B4 {pred.b4_score:.4f} ≠ expected {b4_expected:.2f}"
    )
    assert pred.b3_category == b3_cat_expected, (
        f"{row['name']}: B3 category {pred.b3_category!r} ≠ {b3_cat_expected!r}"
    )
    assert pred.b4_category == b4_cat_expected, (
        f"{row['name']}: B4 category {pred.b4_category!r} ≠ {b4_cat_expected!r}"
    )


def test_b4_always_greater_than_b3() -> None:
    """Primary biodegradation (B4) is faster than ultimate (B3): score B4 > B3 always."""
    for row in _FIXTURE_ROWS:
        pred = predict(row["smiles"])
        assert pred.b4_score > pred.b3_score, (
            f"{row['name']}: B4 ({pred.b4_score:.2f}) ≤ B3 ({pred.b3_score:.2f}) — "
            "violates primary-faster-than-ultimate invariant"
        )


def test_invariants_for_canonical_smiles() -> None:
    """Predictions are determined by the canonical structure, not the input syntax."""
    p1 = predict("c1ccccc1")
    p2 = predict("C1=CC=CC=C1")  # kekulized benzene
    assert math.isclose(p1.b3_score, p2.b3_score, abs_tol=1e-9)
    assert math.isclose(p1.b4_score, p2.b4_score, abs_tol=1e-9)


def test_model_version_string() -> None:
    pred = predict("C")
    assert pred.model_version == MODEL_VERSION
    assert "1994" in MODEL_VERSION or "boethling" in MODEL_VERSION.lower()


def test_fragment_counts_round_trip() -> None:
    """The fragment_counts dict should expose every loaded fragment id."""
    from episuite_ports.biowin.fragments import load_fragments

    pred = predict("CCO")
    assert set(pred.fragment_counts.keys()) == {f.id for f in load_fragments()}
    # ethanol → exactly one aliphatic alcohol
    assert pred.fragment_counts["aliphatic_alcohol"] == 1
