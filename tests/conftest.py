import pytest
from rdkit import Chem


@pytest.fixture(scope="session")
def benzene_mol() -> Chem.Mol:
    mol = Chem.MolFromSmiles("c1ccccc1")
    assert mol is not None, "RDKit failed to parse benzene — environment is broken"
    return mol
