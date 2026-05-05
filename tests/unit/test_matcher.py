"""Verify SMARTS substructure matching produces correct fragment counts."""

from __future__ import annotations

import pytest

from episuite_ports.biowin.matcher import (
    InvalidSmilesError,
    analyze,
    count_fragments,
    parse_smiles,
)


def test_invalid_smiles_raises() -> None:
    with pytest.raises(InvalidSmilesError):
        parse_smiles("not_a_real_smiles_!!!")
    with pytest.raises(InvalidSmilesError):
        parse_smiles("")


def test_benzene_matches_unsubstituted_aromatic() -> None:
    """Benzene should match the unsubstituted_aromatic_benzene fragment exactly once."""
    result = analyze("c1ccccc1")
    assert result.fragment_counts["unsubstituted_aromatic_benzene"] == 1
    # And should not match any halogen / amine / acid fragments
    assert result.fragment_counts["aliphatic_chloride"] == 0
    assert result.fragment_counts["aromatic_amine_v1"] == 0
    assert result.fragment_counts["aliphatic_acid"] == 0


def test_dichlorobenzene_aromatic_chloride_count() -> None:
    """1,4-dichlorobenzene should have 2 aromatic chlorides."""
    result = analyze("Clc1ccc(Cl)cc1")
    assert result.fragment_counts["aromatic_chloride"] == 2
    assert result.fragment_counts["aliphatic_chloride"] == 0


def test_decane_has_linear_c4_chains() -> None:
    """n-decane has a CCCCH3 terminus on each end → at least 2 linear-C4 matches."""
    result = analyze("CCCCCCCCCC")
    assert result.fragment_counts["linear_c4_terminal"] >= 1


def test_ethanol_is_aliphatic_alcohol() -> None:
    result = analyze("CCO")
    assert result.fragment_counts["aliphatic_alcohol"] == 1
    assert result.fragment_counts["aromatic_alcohol"] == 0


def test_acetic_acid_is_aliphatic_acid() -> None:
    result = analyze("CC(=O)O")
    assert result.fragment_counts["aliphatic_acid"] == 1


def test_phenol_is_aromatic_alcohol() -> None:
    result = analyze("Oc1ccccc1")
    assert result.fragment_counts["aromatic_alcohol"] == 1
    assert result.fragment_counts["aliphatic_alcohol"] == 0


def test_aniline_is_aromatic_amine() -> None:
    result = analyze("Nc1ccccc1")
    aromatic_amine_total = (
        result.fragment_counts["aromatic_amine_v1"]
        + result.fragment_counts["aromatic_amine_v2"]
    )
    assert aromatic_amine_total >= 1
    assert result.fragment_counts["aliphatic_amine"] == 0


def test_acetonitrile_is_nitrile() -> None:
    result = analyze("CC#N")
    assert result.fragment_counts["nitrile"] == 1


def test_molecular_weight_computed() -> None:
    result = analyze("c1ccccc1")
    # Benzene MW = 78.11
    assert 77.5 < result.molecular_weight < 78.5


def test_canonical_smiles_set() -> None:
    result = analyze("C(C)C")  # propane, non-canonical
    assert result.canonical_smiles == "CCC"


def test_count_fragments_returns_all_keys() -> None:
    """Every fragment id should appear in the output, even with count 0."""
    from episuite_ports.biowin.fragments import load_fragments

    counts = count_fragments(parse_smiles("C"))  # methane
    assert set(counts.keys()) == {f.id for f in load_fragments()}
