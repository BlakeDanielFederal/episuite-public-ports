"""Vapor-pressure unit tests against literature values."""

from __future__ import annotations

import math

import pytest

from episuite_ports.mpbpwin.vapor import (
    P_REF_MMHG,
    P_REF_PA,
    estimate_vp,
)


def test_at_boiling_point_returns_one_atm() -> None:
    """At T = Tb, vapor pressure should equal 1 atm by construction."""
    r = estimate_vp(tb_k=350.0, tm_k=200.0, hvap_j_per_mol=30000.0, t_k=350.0)
    assert math.isclose(r.vapor_pressure_pa, P_REF_PA, rel_tol=1e-6)
    assert math.isclose(r.vapor_pressure_mmhg, P_REF_MMHG, rel_tol=1e-6)
    # At T == Tb the substance is on the liquid/gas boundary; we classify as
    # liquid (T > Tb is gas).
    assert r.phase_at_25c == "liquid"


def test_benzene_vp_matches_literature() -> None:
    """Benzene VP at 25°C is ~12,700 Pa (95 mm Hg). Allow a factor-of-2 tolerance."""
    r = estimate_vp(tb_k=353.25, tm_k=278.65, hvap_j_per_mol=33_900.0, t_k=298.15)
    # Literature: ~12,700 Pa
    assert 5_000.0 < r.vapor_pressure_pa < 25_000.0
    assert r.phase_at_25c == "liquid"
    assert not r.melting_point_correction_applied


def test_naphthalene_solid_correction_applied() -> None:
    """Naphthalene Tm = 354 K, so at 298 K it's a solid; correction should apply."""
    r = estimate_vp(tb_k=491.0, tm_k=354.0, hvap_j_per_mol=43_000.0, t_k=298.15)
    assert r.phase_at_25c == "solid"
    assert r.melting_point_correction_applied
    # Naphthalene VP at 25°C ~11 Pa (0.082 mm Hg). Wide tolerance for the
    # Walden-rule average ΔSf approximation.
    assert 0.5 < r.vapor_pressure_pa < 200.0


def test_no_correction_when_liquid() -> None:
    r = estimate_vp(tb_k=353.0, tm_k=278.0, hvap_j_per_mol=33_900.0)
    assert r.method == "clausius-clapeyron-from-Tb"
    assert not r.melting_point_correction_applied


def test_correction_when_solid() -> None:
    r = estimate_vp(tb_k=491.0, tm_k=354.0, hvap_j_per_mol=43_000.0)
    assert "walden" in r.method


def test_trouton_fallback_when_hvap_missing() -> None:
    """If ΔHvap is unknown, fall back on Trouton's rule (ΔSv = 88 J/mol/K)."""
    r = estimate_vp(tb_k=353.0, tm_k=278.0, hvap_j_per_mol=None)
    # Should still give a sensible benzene-ish VP
    assert 1_000.0 < r.vapor_pressure_pa < 50_000.0


def test_invalid_tb_raises() -> None:
    with pytest.raises(ValueError):
        estimate_vp(tb_k=0.0, tm_k=200.0, hvap_j_per_mol=30000.0)
    with pytest.raises(ValueError):
        estimate_vp(tb_k=-100.0, tm_k=200.0, hvap_j_per_mol=30000.0)


def test_lower_temperature_lower_vp() -> None:
    """VP should decrease monotonically with temperature for liquids."""
    r_warm = estimate_vp(tb_k=353.0, tm_k=278.0, hvap_j_per_mol=33_900.0, t_k=308.0)
    r_cold = estimate_vp(tb_k=353.0, tm_k=278.0, hvap_j_per_mol=33_900.0, t_k=288.0)
    assert r_warm.vapor_pressure_pa > r_cold.vapor_pressure_pa
