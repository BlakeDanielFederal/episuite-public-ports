"""MPBPWIN orchestrator — runs Joback + Gold-Ogle + Mackay VP in one call."""

from __future__ import annotations

from dataclasses import dataclass

from .joback import JobackError
from .joback import estimate as joback_estimate
from .melting import averaged_tm, gold_ogle_tm
from .vapor import estimate_vp

MODEL_VERSION = "joback1987 + gold-ogle1969 + mackay-clausius-clapeyron"

K_TO_C = 273.15


@dataclass(frozen=True)
class MpBpVpPrediction:
    smiles: str
    canonical_smiles: str
    molecular_weight: float

    boiling_point_c: float
    boiling_point_method: str

    melting_point_c: float
    melting_point_method: str
    melting_point_joback_c: float
    melting_point_gold_ogle_c: float

    vapor_pressure_pa_25c: float
    vapor_pressure_mmhg_25c: float
    vapor_pressure_method: str
    phase_at_25c: str

    model_version: str = MODEL_VERSION


def predict(smiles: str) -> MpBpVpPrediction:
    """Run the full MPBPWIN pipeline on a SMILES string.

    Raises JobackError if Joback cannot classify all groups in the structure
    (e.g. water, methane, transition metals).
    """
    j = joback_estimate(smiles)

    tb_k = j.tb_kelvin
    joback_tm_k = j.tm_kelvin
    gold_ogle_tm_k = gold_ogle_tm(tb_k)
    mp_avg_k = averaged_tm(joback_tm_k, tb_k)

    vp = estimate_vp(tb_k=tb_k, tm_k=mp_avg_k, hvap_j_per_mol=j.hvap_j_per_mol)

    return MpBpVpPrediction(
        smiles=j.smiles,
        canonical_smiles=j.canonical_smiles,
        molecular_weight=j.molecular_weight,
        boiling_point_c=tb_k - K_TO_C,
        boiling_point_method="joback1987",
        melting_point_c=mp_avg_k - K_TO_C,
        melting_point_method="average(joback1987, gold-ogle1969)",
        melting_point_joback_c=joback_tm_k - K_TO_C,
        melting_point_gold_ogle_c=gold_ogle_tm_k - K_TO_C,
        vapor_pressure_pa_25c=vp.vapor_pressure_pa,
        vapor_pressure_mmhg_25c=vp.vapor_pressure_mmhg,
        vapor_pressure_method=vp.method,
        phase_at_25c=vp.phase_at_25c,
    )


__all__ = [
    "MODEL_VERSION",
    "JobackError",
    "MpBpVpPrediction",
    "predict",
]
