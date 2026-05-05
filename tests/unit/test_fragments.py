"""Sanity-check the packaged coefficient JSON loads and validates."""

from __future__ import annotations

import math

import pytest
from rdkit import Chem

from episuite_ports.biowin.fragments import (
    Fragment,
    load_coefficients,
    load_fragments,
)


def test_load_returns_fragments() -> None:
    frags = load_fragments()
    assert isinstance(frags, tuple)
    assert len(frags) == 41, f"Expected 41 fragment SMARTS, got {len(frags)}"
    assert all(isinstance(f, Fragment) for f in frags)


def test_intercepts_and_mw_coefficients() -> None:
    coefs = load_coefficients()
    assert math.isclose(coefs.intercept_ultimate, 3.19917051, abs_tol=1e-6)
    assert math.isclose(coefs.intercept_primary, 3.847737, abs_tol=1e-6)
    assert math.isclose(coefs.mw_coefficient_ultimate, -0.00220987, abs_tol=1e-9)
    assert math.isclose(coefs.mw_coefficient_primary, -0.001442756, abs_tol=1e-9)


def test_every_fragment_id_unique() -> None:
    frags = load_fragments()
    ids = [f.id for f in frags]
    assert len(ids) == len(set(ids)), "Duplicate fragment ids detected"


@pytest.mark.parametrize("frag", load_fragments(), ids=lambda f: f.id)
def test_smarts_compiles(frag: Fragment) -> None:
    pattern = Chem.MolFromSmarts(frag.smarts)
    assert pattern is not None, f"SMARTS {frag.smarts!r} for {frag.id} failed to compile"


def test_citation_metadata_present() -> None:
    coefs = load_coefficients()
    assert "Boethling" in coefs.citation
    assert "1994" in coefs.citation
    assert "ifsqsar" in coefs.smarts_provenance.lower()
