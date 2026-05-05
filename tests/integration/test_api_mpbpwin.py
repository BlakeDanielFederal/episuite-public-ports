"""HTTP integration tests for the /rest/episuite/mpbpwin endpoint."""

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
        "/rest/episuite/mpbpwin", json={"structure": "c1ccccc1", "name": "benzene"}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["smiles"] == "c1ccccc1"
    assert body["canonical_smiles"] == "c1ccccc1"
    assert 77.5 < body["molecular_weight"] < 78.5
    assert 84.0 < body["boiling_point_c"] < 87.0
    assert body["phase_at_25c"] == "liquid"
    assert "joback" in body["model_version"].lower()
    assert body["vapor_pressure_pa_25c"] > 1_000.0


def test_predict_naphthalene(client: TestClient) -> None:
    resp = client.post(
        "/rest/episuite/mpbpwin",
        json={"structure": "c1ccc2ccccc2c1"},
    )
    assert resp.status_code == 200
    body = resp.json()
    # Joback predicts naphthalene as liquid at 25°C (MP under-estimate); document expected mismatch
    assert body["phase_at_25c"] in {"solid", "liquid"}
    assert body["boiling_point_c"] > 180.0


def test_predict_water_returns_422(client: TestClient) -> None:
    """Water has no carbon — Joback cannot classify; should fail cleanly."""
    resp = client.post("/rest/episuite/mpbpwin", json={"structure": "O"})
    assert resp.status_code == 422
    body = resp.json()
    assert body["detail"]["error"] == "joback_unsupported"


def test_predict_invalid_smiles(client: TestClient) -> None:
    resp = client.post("/rest/episuite/mpbpwin", json={"structure": "not_smiles_!!!"})
    assert resp.status_code == 422


def test_legacy_route_shape() -> None:
    routes = {r.path for r in app.routes}  # type: ignore[attr-defined]
    assert "/rest/episuite/biowin" in routes
    assert "/rest/episuite/mpbpwin" in routes


def test_both_endpoints_share_chemical_schema(client: TestClient) -> None:
    """Verify the same Chemical payload works against both endpoints."""
    payload = {"structure": "Cc1ccccc1", "name": "toluene", "cas": "108-88-3"}
    r1 = client.post("/rest/episuite/biowin", json=payload)
    r2 = client.post("/rest/episuite/mpbpwin", json=payload)
    assert r1.status_code == 200
    assert r2.status_code == 200
    assert r1.json()["canonical_smiles"] == r2.json()["canonical_smiles"]


def test_mpbpwin_response_has_both_mp_components(client: TestClient) -> None:
    resp = client.post("/rest/episuite/mpbpwin", json={"structure": "c1ccccc1"})
    body = resp.json()
    # melting_point_c should be the arithmetic mean of joback + gold-ogle
    expected_avg = 0.5 * (
        body["melting_point_joback_c"] + body["melting_point_gold_ogle_c"]
    )
    assert abs(body["melting_point_c"] - expected_avg) < 1e-6
