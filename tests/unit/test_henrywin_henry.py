"""Thermodynamic combiner unit tests for Henry's Law."""

from __future__ import annotations

import math

import pytest

from episuite_ports.henrywin.henry import (
    R_ATM_M3_PER_MOL_K,
    T_25C_K,
    combine,
)


def test_combine_known_inputs() -> None:
    """Hand-calculate: P_vap=101325 Pa (1 atm), log Sw=-2 (mol/L) -> log H = 0 - (-2) - 3 = -1."""
    h = combine(p_vap_pa=101_325.0, log_sw_mol_per_L=-2.0)
    assert math.isclose(h.log_h_atm_m3_per_mol, -1.0, abs_tol=1e-9)
    assert math.isclose(h.h_atm_m3_per_mol, 0.1, abs_tol=1e-9)


def test_dimensionless_form() -> None:
    """H' = H / (R · T)."""
    h = combine(p_vap_pa=101_325.0, log_sw_mol_per_L=-2.0)
    expected_dimless = h.h_atm_m3_per_mol / (R_ATM_M3_PER_MOL_K * T_25C_K)
    assert math.isclose(h.h_dimensionless, expected_dimless, rel_tol=1e-12)


def test_invalid_pvap_raises() -> None:
    with pytest.raises(ValueError):
        combine(p_vap_pa=0.0, log_sw_mol_per_L=-2.0)
    with pytest.raises(ValueError):
        combine(p_vap_pa=-1.0, log_sw_mol_per_L=-2.0)


def test_high_volatility_high_h() -> None:
    """Higher vapor pressure → higher Henry's Law constant for fixed solubility."""
    h_low = combine(p_vap_pa=100.0, log_sw_mol_per_L=-2.0)
    h_high = combine(p_vap_pa=10_000.0, log_sw_mol_per_L=-2.0)
    assert h_high.h_atm_m3_per_mol > h_low.h_atm_m3_per_mol


def test_lower_solubility_higher_h() -> None:
    """Lower water solubility → higher Henry's Law constant (for fixed VP)."""
    h_soluble = combine(p_vap_pa=1_000.0, log_sw_mol_per_L=0.0)  # 1 mol/L
    h_insoluble = combine(p_vap_pa=1_000.0, log_sw_mol_per_L=-5.0)  # 1e-5 mol/L
    assert h_insoluble.h_atm_m3_per_mol > h_soluble.h_atm_m3_per_mol
