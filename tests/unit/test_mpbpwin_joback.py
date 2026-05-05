"""Unit tests for the Joback wrapper + Gold-Ogle melting-point method."""

from __future__ import annotations

import math

import pytest

from episuite_ports.mpbpwin.joback import JobackError, estimate
from episuite_ports.mpbpwin.melting import averaged_tm, gold_ogle_tm


def test_benzene_estimate() -> None:
    r = estimate("c1ccccc1")
    assert r.smiles == "c1ccccc1"
    assert r.canonical_smiles == "c1ccccc1"
    assert 77.5 < r.molecular_weight < 79.0
    # Joback benzene Tb is ~358 K
    assert 350.0 < r.tb_kelvin < 365.0
    # Joback benzene Tm is ~171 K (real benzene MP=278.6K)
    # Joback is known to under-estimate aromatic MP.
    assert r.tm_kelvin > 0.0
    # Hvap should be present for benzene
    assert r.hvap_j_per_mol is not None
    assert r.hvap_j_per_mol > 20_000.0


def test_ethanol_estimate() -> None:
    r = estimate("CCO")
    # Joback Tb ethanol ~337 K (actual 351K)
    assert 330.0 < r.tb_kelvin < 345.0
    # Joback Tm ethanol ~173 K (actual 159K) — Joback can over-estimate small-alcohol MP
    assert r.tm_kelvin > 0.0


def test_naphthalene_estimate() -> None:
    r = estimate("c1ccc2ccccc2c1")
    # Naphthalene Tb actual = 491 K
    assert 460.0 < r.tb_kelvin < 490.0
    assert 110.0 < r.molecular_weight < 130.0


def test_unknown_smiles_raises() -> None:
    with pytest.raises(JobackError):
        estimate("not_a_smiles_!!!")
    with pytest.raises(JobackError):
        estimate("")


def test_water_unsupported() -> None:
    """Joback explicitly cannot handle water (no carbon)."""
    with pytest.raises(JobackError, match="could not classify"):
        estimate("O")


def test_methane_unsupported() -> None:
    """Joback also cannot handle bare methane (single-atom carbon)."""
    with pytest.raises(JobackError, match="could not classify"):
        estimate("C")


def test_gold_ogle_formula() -> None:
    # T_m = 0.5839 × T_b
    assert math.isclose(gold_ogle_tm(500.0), 291.95, abs_tol=0.01)
    assert math.isclose(gold_ogle_tm(298.15), 174.10, abs_tol=0.05)


def test_averaged_tm_is_arithmetic_mean() -> None:
    # 50/50 of Joback and Gold-Ogle
    assert math.isclose(averaged_tm(joback_tm_k=200.0, tb_k=400.0), 0.5 * (200.0 + 0.5839 * 400.0))
