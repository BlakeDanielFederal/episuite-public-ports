"""Fragment registry for BIOWIN3/4 (Boethling et al. 1994)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import cache
from importlib import resources
from typing import Any


@dataclass(frozen=True)
class Fragment:
    id: str
    name: str
    smarts: str
    ultimate_weight: float
    primary_weight: float


@dataclass(frozen=True)
class CoefficientSet:
    """Loaded BIOWIN3+BIOWIN4 coefficient bundle."""

    fragments: tuple[Fragment, ...]
    intercept_ultimate: float
    intercept_primary: float
    mw_coefficient_ultimate: float
    mw_coefficient_primary: float
    citation: str
    smarts_provenance: str


def _coefficients_path() -> Any:
    return resources.files("episuite_ports.biowin.coefficients").joinpath(
        "boethling1994.json"
    )


@cache
def load_coefficients() -> CoefficientSet:
    """Load the Boethling 1994 fragment table from packaged JSON."""
    with _coefficients_path().open("r", encoding="utf-8") as f:
        raw: dict[str, Any] = json.load(f)

    fragments = tuple(
        Fragment(
            id=entry["id"],
            name=entry["name"],
            smarts=entry["smarts"],
            ultimate_weight=float(entry["ultimate_weight"]),
            primary_weight=float(entry["primary_weight"]),
        )
        for entry in raw["fragments"]
    )

    return CoefficientSet(
        fragments=fragments,
        intercept_ultimate=float(raw["intercept_ultimate"]),
        intercept_primary=float(raw["intercept_primary"]),
        mw_coefficient_ultimate=float(raw["mw_coefficient_ultimate"]),
        mw_coefficient_primary=float(raw["mw_coefficient_primary"]),
        citation=raw["citation"],
        smarts_provenance=raw["smarts_provenance"],
    )


def load_fragments() -> tuple[Fragment, ...]:
    return load_coefficients().fragments
