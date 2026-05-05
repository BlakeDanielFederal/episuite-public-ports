"""Yalkowsky General Solubility Equation (GSE).

Yalkowsky, S. H.; Valvani, S. C. (1980). "Solubility and partitioning. I.
Solubility of nonelectrolytes in water." J. Pharm. Sci. 69(8): 912–922.

The GSE estimates the molar aqueous solubility of organic non-electrolytes
from log K_ow and melting point:

    log10 S_w (mol/L) = 0.5 − log10 K_ow − 0.01 · max(T_m,C − 25, 0)

Where:
- S_w   : aqueous solubility in mol/L (molar)
- K_ow  : octanol-water partition coefficient (we use Wildman-Crippen via RDKit)
- T_m,C : melting point in °C; the (T_m − 25) term is set to 0 for liquids

Limitations (well-documented in the literature):
  * accurate to ±0.5 log unit for "well-behaved" non-electrolytes in the GSE
    training domain
  * less accurate for rigid, highly polar, or hydrogen-bonding compounds
  * not appropriate for ionic species or very flexible large molecules
"""

from __future__ import annotations

from rdkit import Chem
from rdkit.Chem import Crippen


def crippen_logkow(mol: Chem.Mol) -> float:
    """Wildman-Crippen 1999 atom-contribution log K_ow."""
    return float(Crippen.MolLogP(mol))  # type: ignore[attr-defined]


def yalkowsky_log_sw_mol_per_L(log_kow: float, tm_celsius: float) -> float:
    """Yalkowsky GSE: log10 S_w (mol/L) from log K_ow and melting point in °C.

    For liquids (T_m,C ≤ 25), the melting-point correction is zero — only the
    log K_ow term contributes beyond the +0.5 intercept.
    """
    mp_correction = -0.01 * max(tm_celsius - 25.0, 0.0)
    return 0.5 - log_kow + mp_correction


def yalkowsky_sw_mol_per_L(log_kow: float, tm_celsius: float) -> float:
    """Linear-scale aqueous solubility in mol/L."""
    return float(10.0 ** yalkowsky_log_sw_mol_per_L(log_kow, tm_celsius))
