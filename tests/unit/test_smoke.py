from rdkit import Chem


def test_truthy() -> None:
    assert True


def test_rdkit_environment(benzene_mol: Chem.Mol) -> None:
    assert benzene_mol.GetNumAtoms() == 6
    assert all(atom.GetIsAromatic() for atom in benzene_mol.GetAtoms())


def test_package_importable() -> None:
    import episuite_ports

    assert episuite_ports.__version__ == "0.3.0"
