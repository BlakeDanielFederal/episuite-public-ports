"""Reference-set regression tests for the full MPBPWIN pipeline.

The "expected" values are this package's own predictions, captured at
implementation time. Tests therefore catch unintended numerical drift
across releases. Literature values are tracked in the same fixture for
human-readable cross-checking.

Tolerance windows:
  - BP: ±0.5 °C
  - MP: ±0.5 °C
  - VP: ±2 % relative (Joback predictions vary slightly between thermo versions)
"""

from __future__ import annotations

import csv
import math
from pathlib import Path

import pytest

from episuite_ports.mpbpwin import MODEL_VERSION, predict
from episuite_ports.mpbpwin.joback import JobackError

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "mpbpwin_reference.csv"


def _load_fixture() -> list[dict[str, str]]:
    with FIXTURE.open(newline="") as f:
        return list(csv.DictReader(f))


_FIXTURE_ROWS = _load_fixture()


@pytest.mark.parametrize("row", _FIXTURE_ROWS, ids=[r["name"] for r in _FIXTURE_ROWS])
def test_reference_compound(row: dict[str, str]) -> None:
    smiles = row["smiles"]
    bp_expected = float(row["bp_c_pred"])
    mp_expected = float(row["mp_c_pred"])
    vp_expected = float(row["vp_pa_pred"])
    phase_expected = row["phase_25c"]

    pred = predict(smiles)

    assert math.isclose(pred.boiling_point_c, bp_expected, abs_tol=0.5), (
        f"{row['name']}: BP {pred.boiling_point_c:.2f}°C ≠ {bp_expected:.2f}°C"
    )
    assert math.isclose(pred.melting_point_c, mp_expected, abs_tol=0.5), (
        f"{row['name']}: MP {pred.melting_point_c:.2f}°C ≠ {mp_expected:.2f}°C"
    )
    assert math.isclose(pred.vapor_pressure_pa_25c, vp_expected, rel_tol=0.02), (
        f"{row['name']}: VP {pred.vapor_pressure_pa_25c:.4g} Pa "
        f"≠ {vp_expected:.4g} Pa"
    )
    assert pred.phase_at_25c == phase_expected, (
        f"{row['name']}: phase {pred.phase_at_25c!r} ≠ {phase_expected!r}"
    )


def test_predict_water_raises() -> None:
    with pytest.raises(JobackError):
        predict("O")


def test_predict_invalid_smiles_raises() -> None:
    with pytest.raises(JobackError):
        predict("not_a_smiles_!!!")


def test_model_version_reported() -> None:
    pred = predict("c1ccccc1")
    assert pred.model_version == MODEL_VERSION
    assert "joback" in MODEL_VERSION.lower()


def test_mp_average_is_arithmetic_mean() -> None:
    """The reported MP must equal 0.5 × (Joback MP + Gold-Ogle MP)."""
    pred = predict("c1ccccc1")
    expected = 0.5 * (pred.melting_point_joback_c + pred.melting_point_gold_ogle_c)
    assert math.isclose(pred.melting_point_c, expected, abs_tol=1e-6)


def test_canonical_smiles_invariant() -> None:
    """Predictions are independent of input SMILES syntax."""
    p1 = predict("c1ccccc1")
    p2 = predict("C1=CC=CC=C1")
    assert math.isclose(p1.boiling_point_c, p2.boiling_point_c, abs_tol=1e-6)
    assert math.isclose(p1.vapor_pressure_pa_25c, p2.vapor_pressure_pa_25c, abs_tol=1e-3)
