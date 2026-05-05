"""Thin wrapper around `thermo.Joback` for melting + boiling point estimation.

Joback & Reid (1987) is an additive group-contribution method:
    Tb = 198.2 + Σ ΔTb_i
    Tm = 122.5 + Σ ΔTm_i

The group-contribution coefficients are the same ones used inside EPI Suite's
MPBPWIN (which extends Joback's original 41 groups slightly). thermo's
implementation tracks the canonical Joback set.
"""

from __future__ import annotations

from dataclasses import dataclass

from rdkit import Chem
from thermo import Joback

K_TO_C = 273.15


class JobackError(ValueError):
    """Joback could not classify all atoms in the input structure."""


@dataclass(frozen=True)
class JobackResult:
    smiles: str
    canonical_smiles: str
    molecular_weight: float
    tb_kelvin: float
    tm_kelvin: float
    hvap_j_per_mol: float | None
    hfus_j_per_mol: float | None
    group_counts: dict[int, int]


def estimate(smiles: str) -> JobackResult:
    """Run Joback group contribution on a SMILES string.

    Raises JobackError if Joback cannot classify all atoms (typical for
    very small molecules like water/methane, or unusual elements).
    """
    if not isinstance(smiles, str) or not smiles.strip():
        raise JobackError("SMILES must be a non-empty string")

    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise JobackError(f"RDKit could not parse SMILES: {smiles!r}")

    j = Joback(smiles)
    if not j.success:
        raise JobackError(f"Joback could not classify all groups: {j.status}")

    counts: dict[int, int] = dict(j.counts)
    tb = float(Joback.Tb(counts))
    tm = float(Joback.Tm(counts))

    # Hvap and Hfus are nice-to-haves; thermo returns None or raises if it
    # cannot estimate them. Wrap defensively.
    try:
        hvap_val = Joback.Hvap(counts)
        hvap = float(hvap_val) if hvap_val is not None else None
    except Exception:  # pragma: no cover — guard against thermo regressions
        hvap = None
    try:
        hfus_val = Joback.Hfus(counts)
        hfus = float(hfus_val) if hfus_val is not None else None
    except Exception:  # pragma: no cover
        hfus = None

    return JobackResult(
        smiles=smiles,
        canonical_smiles=Chem.MolToSmiles(mol),
        molecular_weight=float(j.MW),
        tb_kelvin=tb,
        tm_kelvin=tm,
        hvap_j_per_mol=hvap,
        hfus_j_per_mol=hfus,
        group_counts=counts,
    )
