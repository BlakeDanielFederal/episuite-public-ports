"""HTTP integration tests for the FastAPI gateway."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from episuite_ports.api import app


@pytest.fixture(scope="module")
def client() -> Iterator[TestClient]:
    with TestClient(app) as c:
        yield c


def test_health(client: TestClient) -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["service"] == "episuite-ports"
    assert "rdkit" in body and body["rdkit"]
    assert body["version"] == "0.3.0"


def test_predict_benzene(client: TestClient) -> None:
    resp = client.post("/rest/episuite/biowin", json={"structure": "c1ccccc1"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["smiles"] == "c1ccccc1"
    assert body["canonical_smiles"] == "c1ccccc1"
    assert 77.5 < body["molecular_weight"] < 78.5
    assert abs(body["b3_score"] - 2.44) <= 0.05
    assert abs(body["b4_score"] - 3.39) <= 0.05
    assert body["b3_category"] == "months"
    assert body["b4_category"] == "weeks"
    assert isinstance(body["fragment_counts"], dict)
    assert body["fragment_counts"]["unsubstituted_aromatic_benzene"] == 1


def test_predict_ethanol(client: TestClient) -> None:
    resp = client.post(
        "/rest/episuite/biowin",
        json={"structure": "CCO", "name": "ethanol", "cas": "64-17-5"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["b3_category"] == "weeks"
    assert body["b4_category"] == "days"


def test_predict_invalid_smiles(client: TestClient) -> None:
    resp = client.post(
        "/rest/episuite/biowin", json={"structure": "this_is_not_smiles_!!!"}
    )
    assert resp.status_code == 422


def test_predict_missing_structure(client: TestClient) -> None:
    resp = client.post("/rest/episuite/biowin", json={})
    assert resp.status_code == 422


def test_predict_empty_structure(client: TestClient) -> None:
    resp = client.post("/rest/episuite/biowin", json={"structure": ""})
    assert resp.status_code == 422


def test_legacy_route_shape() -> None:
    """Route prefix must match `[RoutePrefix("rest/episuite")]` from the C# Web API."""
    routes = {r.path for r in app.routes}  # type: ignore[attr-defined]
    assert "/rest/episuite/biowin" in routes
    assert "/health" in routes


def test_long_alkane(client: TestClient) -> None:
    """A long alkyl chain should be classified as readily biodegradable (days)."""
    resp = client.post(
        "/rest/episuite/biowin", json={"structure": "CCCCCCCCCCCCCCCC"}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["b3_category"] in {"weeks", "days"}
    assert body["b4_category"] == "days"
