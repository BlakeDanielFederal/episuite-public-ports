"""Thermodynamic Henry's Law combiner.

H (atm·m³/mol) = P_vap (atm) / C_w_sat (mol/m³)

In log space (and converting S_w from mol/L to mol/m³):

  log10 H_atm_m3_per_mol = log10 P_vap_atm − log10 S_w_mol_L − 3

We also report the dimensionless form:

  H_dimensionless = H_atm_m3_per_mol / (R · T)

with R = 8.20573 × 10⁻⁵ atm·m³/(mol·K) and T = 298.15 K, which gives the
gas/water concentration ratio (a more directly useful number for fate
modeling).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

R_ATM_M3_PER_MOL_K = 8.20573e-5
T_25C_K = 298.15
P_REF_ATM = 1.0  # 101325 Pa


@dataclass(frozen=True)
class HenryDerived:
    log_h_atm_m3_per_mol: float
    h_atm_m3_per_mol: float
    h_dimensionless: float


def combine(p_vap_pa: float, log_sw_mol_per_L: float) -> HenryDerived:
    """Combine vapor pressure and aqueous solubility into a Henry's Law constant."""
    if p_vap_pa <= 0.0:
        raise ValueError(f"p_vap_pa must be positive, got {p_vap_pa}")

    # Convert P_vap from Pa to atm
    log_p_vap_atm = math.log10(p_vap_pa / 101_325.0)

    # log H (atm·m³/mol) = log P_vap (atm) − log S_w (mol/L) − 3
    log_h = log_p_vap_atm - log_sw_mol_per_L - 3.0
    h_linear = 10.0**log_h

    # Dimensionless: H' = H / (R · T)
    h_dim = h_linear / (R_ATM_M3_PER_MOL_K * T_25C_K)

    return HenryDerived(
        log_h_atm_m3_per_mol=log_h,
        h_atm_m3_per_mol=h_linear,
        h_dimensionless=h_dim,
    )
