"""BIOWIN3 (ultimate) + BIOWIN4 (primary) aerobic biodegradation scoring."""

from __future__ import annotations

from dataclasses import dataclass

from .categories import score_to_category
from .fragments import load_coefficients
from .matcher import analyze

MODEL_VERSION = "boethling1994-via-ifsqsar-1.1.1"


@dataclass(frozen=True)
class BiowinPrediction:
    smiles: str
    canonical_smiles: str
    molecular_weight: float
    b3_score: float
    b3_category: str
    b4_score: float
    b4_category: str
    fragment_counts: dict[str, int]
    model_version: str = MODEL_VERSION


def _score(
    counts: dict[str, int],
    weight_attr: str,
    intercept: float,
    mw_coef: float,
    mw: float,
) -> float:
    coefs = load_coefficients()
    total = intercept + mw_coef * mw
    for frag in coefs.fragments:
        weight = float(getattr(frag, weight_attr))
        total += weight * counts.get(frag.id, 0)
    return total


def predict(smiles: str) -> BiowinPrediction:
    """Run BIOWIN3 and BIOWIN4 simultaneously on a SMILES string."""
    coefs = load_coefficients()
    match = analyze(smiles)

    b3 = _score(
        match.fragment_counts,
        "ultimate_weight",
        coefs.intercept_ultimate,
        coefs.mw_coefficient_ultimate,
        match.molecular_weight,
    )
    b4 = _score(
        match.fragment_counts,
        "primary_weight",
        coefs.intercept_primary,
        coefs.mw_coefficient_primary,
        match.molecular_weight,
    )

    return BiowinPrediction(
        smiles=match.smiles,
        canonical_smiles=match.canonical_smiles,
        molecular_weight=match.molecular_weight,
        b3_score=round(b3, 4),
        b3_category=score_to_category(b3),
        b4_score=round(b4, 4),
        b4_category=score_to_category(b4),
        fragment_counts=match.fragment_counts,
    )
