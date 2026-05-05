"""Vapor-pressure estimation at 25 °C via the Mackay/Modified-Grain method.

The full EPI Suite MPBPWIN VP module averages three methods (Antoine, Modified
Grain, Mackay) and applies a melting-point correction for solids. Of those,
the Mackay-style Clausius-Clapeyron with Trouton's rule is fully published and
re-implementable from first principles; the EPI Suite Antoine constants live
in help-file appendices, not peer-reviewed literature.

This module implements:

  1. Liquid VP via Clausius-Clapeyron with the entropy of vaporization derived
     from the input ΔHvap (Joback estimate or Trouton's-rule fallback):

         ln(P / P_ref) = -ΔHvap / R × (1/T - 1/Tb)

  2. For solids (T < Tm), apply a melting-point correction using Walden's rule
     (ΔSf ≈ 56.5 J/mol/K average entropy of fusion for organics):

         log10(P_solid / P_liquid) = -ΔSf / (2.303·R) × (Tm/T - 1)

Both equations are documented in Lyman, Reehl, & Rosenblatt, *Handbook of
Chemical Property Estimation Methods* (American Chemical Society, 1990),
Chapter 14, and replicate Mackay's 1992 multimedia-fugacity formulation.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal

# Physical constants
R_GAS = 8.314462618           # J/(mol·K)
P_REF_PA = 101_325.0          # 1 atm in Pa
P_REF_MMHG = 760.0            # 1 atm in mm Hg
TROUTON_DELTA_SV = 88.0       # J/(mol·K), default ΔSv when ΔHvap unknown
WALDEN_DELTA_SF = 56.5        # J/(mol·K), default ΔSf for solid-state correction

PhaseAt25C = Literal["solid", "liquid", "gas"]


@dataclass(frozen=True)
class VaporPressureResult:
    vapor_pressure_pa: float
    vapor_pressure_mmhg: float
    phase_at_25c: PhaseAt25C
    method: str
    melting_point_correction_applied: bool


def _phase_at_temp(t_k: float, tb_k: float, tm_k: float) -> PhaseAt25C:
    if t_k > tb_k:
        return "gas"
    if t_k < tm_k:
        return "solid"
    return "liquid"


def estimate_vp(
    tb_k: float,
    tm_k: float,
    hvap_j_per_mol: float | None,
    t_k: float = 298.15,
) -> VaporPressureResult:
    """Estimate vapor pressure (Pa and mmHg) at temperature t_k.

    Parameters
    ----------
    tb_k : boiling point in Kelvin (typically from Joback)
    tm_k : melting point in Kelvin (typically from Joback)
    hvap_j_per_mol : heat of vaporization at Tb in J/mol; if None, Trouton's rule used
    t_k : target temperature (default 25 °C = 298.15 K)
    """
    if tb_k <= 0.0:
        raise ValueError(f"Tb must be positive, got {tb_k}")

    delta_sv = (
        hvap_j_per_mol / tb_k if hvap_j_per_mol and hvap_j_per_mol > 0 else TROUTON_DELTA_SV
    )
    delta_hv = delta_sv * tb_k

    # Clausius-Clapeyron from Tb (where P = P_ref) to T
    ln_p_over_pref = -(delta_hv / R_GAS) * (1.0 / t_k - 1.0 / tb_k)
    method = "clausius-clapeyron-from-Tb"

    phase = _phase_at_temp(t_k, tb_k, tm_k)
    correction_applied = False
    if phase == "solid":
        # Solid VP < supercooled-liquid VP. Walden's-rule correction:
        # log10(P_solid / P_liquid) = -ΔSf/(2.303·R) × (Tm/T - 1)
        ln_p_over_pref += -(WALDEN_DELTA_SF / R_GAS) * (tm_k / t_k - 1.0)
        method = "clausius-clapeyron-from-Tb+walden-mp-correction"
        correction_applied = True

    p_pa = P_REF_PA * math.exp(ln_p_over_pref)
    p_mmhg = P_REF_MMHG * math.exp(ln_p_over_pref)

    return VaporPressureResult(
        vapor_pressure_pa=p_pa,
        vapor_pressure_mmhg=p_mmhg,
        phase_at_25c=phase,
        method=method,
        melting_point_correction_applied=correction_applied,
    )
