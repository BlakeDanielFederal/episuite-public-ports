"""HENRYWIN orchestrator — combine Crippen + Yalkowsky + Joback VP into Henry's Law."""

from __future__ import annotations

from dataclasses import dataclass

from rdkit import Chem

from ..mpbpwin.joback import JobackError
from ..mpbpwin.joback import estimate as joback_estimate
from ..mpbpwin.melting import averaged_tm
from ..mpbpwin.vapor import estimate_vp
from .henry import combine
from .water_solubility import crippen_logkow, yalkowsky_log_sw_mol_per_L

MODEL_VERSION = "yalkowsky-gse + crippen-logp + joback-vp + mackay-clausius-clapeyron"
T_25C_K = 298.15
K_TO_C = 273.15


@dataclass(frozen=True)
class HenryPrediction:
    smiles: str
    canonical_smiles: str
    molecular_weight: float

    log_kow_crippen: float
    boiling_point_c: float
    melting_point_c: float
    log_sw_mol_per_L: float
    sw_mol_per_L: float
    vapor_pressure_pa_25c: float
    phase_at_25c: str

    log_h_atm_m3_per_mol: float
    h_atm_m3_per_mol: float
    h_dimensionless: float

    model_version: str = MODEL_VERSION


def predict(smiles: str) -> HenryPrediction:
    """Estimate Henry's Law constant via the thermodynamic stack.

    Raises JobackError if the structure contains atoms Joback cannot classify
    (e.g. water, methane, transition metals).
    """
    mol = Chem.MolFromSmiles(smiles) if isinstance(smiles, str) else None
    if mol is None:
        raise JobackError(f"RDKit could not parse SMILES: {smiles!r}")

    log_kow = crippen_logkow(mol)

    # Use the same Joback pipeline that MPBPWIN uses, so all three
    # estimators agree on Tb / Tm / Hvap for a given input.
    j = joback_estimate(smiles)
    tb_k = j.tb_kelvin
    tm_k = averaged_tm(j.tm_kelvin, tb_k)
    tm_c = tm_k - K_TO_C
    bp_c = tb_k - K_TO_C

    vp = estimate_vp(tb_k=tb_k, tm_k=tm_k, hvap_j_per_mol=j.hvap_j_per_mol, t_k=T_25C_K)

    log_sw = yalkowsky_log_sw_mol_per_L(log_kow=log_kow, tm_celsius=tm_c)
    sw_linear = 10.0**log_sw

    h = combine(p_vap_pa=vp.vapor_pressure_pa, log_sw_mol_per_L=log_sw)

    return HenryPrediction(
        smiles=smiles,
        canonical_smiles=Chem.MolToSmiles(mol),
        molecular_weight=j.molecular_weight,
        log_kow_crippen=log_kow,
        boiling_point_c=bp_c,
        melting_point_c=tm_c,
        log_sw_mol_per_L=log_sw,
        sw_mol_per_L=sw_linear,
        vapor_pressure_pa_25c=vp.vapor_pressure_pa,
        phase_at_25c=vp.phase_at_25c,
        log_h_atm_m3_per_mol=h.log_h_atm_m3_per_mol,
        h_atm_m3_per_mol=h.h_atm_m3_per_mol,
        h_dimensionless=h.h_dimensionless,
    )


__all__ = ["MODEL_VERSION", "HenryPrediction", "JobackError", "predict"]
