"""HTTP integration tests for /rest/episuite/henrywin."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from episuite_ports.api import app


@pytest.fixture(scope="module")
def client() -> Iterator[TestClient]:
    with TestClient(app) as c:
        yield c


def test_predict_benzene(client: TestClient) -> None:
    resp = client.post(
        "/rest/episuite/henrywin", json={"structure": "c1ccccc1", "name": "benzene"}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["smiles"] == "c1ccccc1"
    assert body["canonical_smiles"] == "c1ccccc1"
    assert body["log_h_atm_m3_per_mol"] < 0  # benzene H is ~5e-3, so log H ~ -2.7
    assert body["h_atm_m3_per_mol"] > 0
    assert body["h_dimensionless"] > 0
    assert body["log_kow_crippen"] > 0  # benzene is hydrophobic
    assert "yalkowsky" in body["model_version"].lower()
    assert "crippen" in body["model_version"].lower()


def test_predict_octane_higher_h_than_ethanol(client: TestClient) -> None:
    """Octane should have a Henry's Law constant orders of magnitude higher than ethanol."""
    h_oct = client.post("/rest/episuite/henrywin", json={"structure": "CCCCCCCC"}).json()
    h_eth = client.post("/rest/episuite/henrywin", json={"structure": "CCO"}).json()
    assert h_oct["log_h_atm_m3_per_mol"] > h_eth["log_h_atm_m3_per_mol"]


def test_predict_water_returns_422(client: TestClient) -> None:
    """Water has no carbon — Joback fails, so HENRYWIN does too."""
    resp = client.post("/rest/episuite/henrywin", json={"structure": "O"})
    assert resp.status_code == 422
    body = resp.json()
    assert body["detail"]["error"] == "joback_unsupported"


def test_predict_invalid_smiles_422(client: TestClient) -> None:
    resp = client.post("/rest/episuite/henrywin", json={"structure": "not_smiles_!!!"})
    assert resp.status_code == 422


def test_response_includes_intermediate_quantities(client: TestClient) -> None:
    """For audit/transparency, the response surfaces logKow, BP, MP, Sw, VP."""
    resp = client.post("/rest/episuite/henrywin", json={"structure": "Cc1ccccc1"})
    body = resp.json()
    for key in (
        "log_kow_crippen",
        "boiling_point_c",
        "melting_point_c",
        "log_sw_mol_per_L",
        "sw_mol_per_L",
        "vapor_pressure_pa_25c",
        "phase_at_25c",
        "log_h_atm_m3_per_mol",
        "h_atm_m3_per_mol",
        "h_dimensionless",
    ):
        assert key in body, f"missing intermediate quantity {key!r} in response"


def test_legacy_route_shape() -> None:
    routes = {r.path for r in app.routes}  # type: ignore[attr-defined]
    assert "/rest/episuite/biowin" in routes
    assert "/rest/episuite/mpbpwin" in routes
    assert "/rest/episuite/henrywin" in routes


def test_chemical_payload_works_across_all_three_endpoints(client: TestClient) -> None:
    payload = {"structure": "Cc1ccccc1", "name": "toluene", "cas": "108-88-3"}
    r1 = client.post("/rest/episuite/biowin", json=payload).json()
    r2 = client.post("/rest/episuite/mpbpwin", json=payload).json()
    r3 = client.post("/rest/episuite/henrywin", json=payload).json()
    # All three return the same canonical structure
    assert r1["canonical_smiles"] == r2["canonical_smiles"] == r3["canonical_smiles"]
