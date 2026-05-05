"""RDKit-backed SMARTS substructure matcher for BIOWIN fragments."""

from __future__ import annotations

from dataclasses import dataclass
from functools import cache

from rdkit import Chem
from rdkit.Chem import Descriptors

from .fragments import Fragment, load_fragments


class InvalidSmilesError(ValueError):
    """Raised when RDKit cannot parse the supplied SMILES."""


@dataclass(frozen=True)
class MatchResult:
    smiles: str
    canonical_smiles: str
    molecular_weight: float
    fragment_counts: dict[str, int]


@cache
def _compiled_fragments() -> tuple[tuple[Fragment, Chem.Mol], ...]:
    compiled: list[tuple[Fragment, Chem.Mol]] = []
    for frag in load_fragments():
        pattern = Chem.MolFromSmarts(frag.smarts)
        if pattern is None:
            raise RuntimeError(
                f"Failed to compile SMARTS for fragment '{frag.id}': {frag.smarts!r}"
            )
        compiled.append((frag, pattern))
    return tuple(compiled)


def parse_smiles(smiles: str) -> Chem.Mol:
    """Parse a SMILES string into an RDKit Mol or raise InvalidSmilesError."""
    if not isinstance(smiles, str) or not smiles.strip():
        raise InvalidSmilesError("SMILES must be a non-empty string")
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise InvalidSmilesError(f"RDKit could not parse SMILES: {smiles!r}")
    return mol


def count_fragments(mol: Chem.Mol) -> dict[str, int]:
    """Count non-overlapping matches per fragment id.

    Uses RDKit's `uniquify=True` on `GetSubstructMatches` so that symmetric
    matches of the same atom set are not double-counted.
    """
    counts: dict[str, int] = {}
    for frag, pattern in _compiled_fragments():
        matches = mol.GetSubstructMatches(pattern, uniquify=True)
        counts[frag.id] = len(matches)
    return counts


def analyze(smiles: str) -> MatchResult:
    """Parse SMILES, compute MW, and count all BIOWIN fragments."""
    mol = parse_smiles(smiles)
    canonical = Chem.MolToSmiles(mol)
    mw = float(Descriptors.MolWt(mol))  # type: ignore[attr-defined]
    counts = count_fragments(mol)
    return MatchResult(
        smiles=smiles,
        canonical_smiles=canonical,
        molecular_weight=mw,
        fragment_counts=counts,
    )
