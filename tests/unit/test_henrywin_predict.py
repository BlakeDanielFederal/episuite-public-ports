"""End-to-end regression tests for HENRYWIN predict()."""

from __future__ import annotations

import csv
import math
from pathlib import Path

import pytest

from episuite_ports.henrywin import MODEL_VERSION, predict
from episuite_ports.henrywin.henrywin import JobackError

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "henrywin_reference.csv"


def _load_fixture() -> list[dict[str, str]]:
    with FIXTURE.open(newline="") as f:
        return list(csv.DictReader(f))


_FIXTURE_ROWS = _load_fixture()


@pytest.mark.parametrize("row", _FIXTURE_ROWS, ids=[r["name"] for r in _FIXTURE_ROWS])
def test_reference_compound(row: dict[str, str]) -> None:
    smiles = row["smiles"]
    log_h_expected = float(row["log_h_pred"])
    phase_expected = row["phase"]
    h_dim_expected = float(row["h_dim_pred"])

    pred = predict(smiles)

    # Regression baseline: ±0.05 log unit
    assert math.isclose(pred.log_h_atm_m3_per_mol, log_h_expected, abs_tol=0.05), (
        f"{row['name']}: log H {pred.log_h_atm_m3_per_mol:.3f} ≠ {log_h_expected:.3f}"
    )
    assert pred.phase_at_25c == phase_expected
    # Dimensionless H within 5% relative
    assert math.isclose(pred.h_dimensionless, h_dim_expected, rel_tol=0.05), (
        f"{row['name']}: H_dim {pred.h_dimensionless:.4g} ≠ {h_dim_expected:.4g}"
    )


def test_water_raises_joback_error() -> None:
    with pytest.raises(JobackError):
        predict("O")


def test_methane_raises_joback_error() -> None:
    with pytest.raises(JobackError):
        predict("C")


def test_invalid_smiles_raises() -> None:
    with pytest.raises(JobackError):
        predict("not_smiles_!!!")


def test_model_version_string() -> None:
    pred = predict("c1ccccc1")
    assert pred.model_version == MODEL_VERSION
    for token in ("yalkowsky", "crippen", "joback", "mackay"):
        assert token in MODEL_VERSION.lower()


def test_volatile_higher_h_than_polar() -> None:
    """Octane should have far higher Henry constant than ethanol."""
    h_octane = predict("CCCCCCCC")
    h_ethanol = predict("CCO")
    assert h_octane.log_h_atm_m3_per_mol > h_ethanol.log_h_atm_m3_per_mol


def test_canonical_invariant() -> None:
    p1 = predict("c1ccccc1")
    p2 = predict("C1=CC=CC=C1")
    assert math.isclose(p1.log_h_atm_m3_per_mol, p2.log_h_atm_m3_per_mol, abs_tol=1e-6)


def test_response_includes_intermediate_quantities() -> None:
    """Response must surface logKow, BP, MP, Sw, VP for transparency."""
    pred = predict("Cc1ccccc1")  # toluene
    assert pred.log_kow_crippen > 0.0  # toluene is hydrophobic
    assert pred.boiling_point_c > 50.0
    assert pred.melting_point_c < pred.boiling_point_c
    assert pred.vapor_pressure_pa_25c > 0.0
    assert pred.sw_mol_per_L > 0.0
