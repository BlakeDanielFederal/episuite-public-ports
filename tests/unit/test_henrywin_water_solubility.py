"""Yalkowsky GSE + Crippen logP unit tests."""

from __future__ import annotations

import math

from rdkit import Chem

from episuite_ports.henrywin.water_solubility import (
    crippen_logkow,
    yalkowsky_log_sw_mol_per_L,
    yalkowsky_sw_mol_per_L,
)


def test_crippen_logkow_benzene() -> None:
    mol = Chem.MolFromSmiles("c1ccccc1")
    lp = crippen_logkow(mol)
    # Crippen benzene logP ~1.69 (literature 2.13; Crippen systematically low)
    assert 1.5 < lp < 2.0


def test_crippen_logkow_octane_higher_than_methanol() -> None:
    mol_oct = Chem.MolFromSmiles("CCCCCCCC")
    mol_meoh = Chem.MolFromSmiles("CO")
    assert crippen_logkow(mol_oct) > crippen_logkow(mol_meoh)


def test_yalkowsky_liquid_no_mp_correction() -> None:
    """For liquids (Tm <= 25°C), the (Tm-25) correction is zero."""
    log_sw_liquid = yalkowsky_log_sw_mol_per_L(log_kow=2.0, tm_celsius=10.0)
    # log Sw = 0.5 - 2.0 - 0 = -1.5
    assert math.isclose(log_sw_liquid, -1.5, abs_tol=1e-9)


def test_yalkowsky_liquid_below_25c() -> None:
    """A compound with Tm = -50 °C should still get the +0 correction."""
    log_sw = yalkowsky_log_sw_mol_per_L(log_kow=3.5, tm_celsius=-50.0)
    assert math.isclose(log_sw, 0.5 - 3.5, abs_tol=1e-9)


def test_yalkowsky_solid_correction_applies() -> None:
    """For Tm = 100 °C, correction = -0.01 × 75 = -0.75."""
    log_sw = yalkowsky_log_sw_mol_per_L(log_kow=2.0, tm_celsius=100.0)
    # log Sw = 0.5 - 2.0 - 0.75 = -2.25
    assert math.isclose(log_sw, -2.25, abs_tol=1e-9)


def test_yalkowsky_linear_form_consistent_with_log() -> None:
    log_sw = yalkowsky_log_sw_mol_per_L(log_kow=1.0, tm_celsius=50.0)
    sw = yalkowsky_sw_mol_per_L(log_kow=1.0, tm_celsius=50.0)
    assert math.isclose(sw, 10.0**log_sw, rel_tol=1e-12)


def test_yalkowsky_higher_kow_lower_solubility() -> None:
    sw_polar = yalkowsky_sw_mol_per_L(log_kow=0.5, tm_celsius=10.0)
    sw_lipophilic = yalkowsky_sw_mol_per_L(log_kow=5.0, tm_celsius=10.0)
    assert sw_polar > sw_lipophilic


def test_yalkowsky_higher_mp_lower_solubility() -> None:
    """For solids, increasing MP decreases predicted aqueous solubility."""
    sw_low_mp = yalkowsky_sw_mol_per_L(log_kow=2.0, tm_celsius=50.0)
    sw_high_mp = yalkowsky_sw_mol_per_L(log_kow=2.0, tm_celsius=200.0)
    assert sw_low_mp > sw_high_mp
