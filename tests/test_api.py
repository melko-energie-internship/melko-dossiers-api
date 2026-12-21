"""Tests unitaires et d'intégration HTTP pour l'API melko-dossiers-api."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.store import store

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_in_memory_store() -> None:
    """Garantit un état initial propre et isolé avant chaque test."""
    store.reset()


def test_dashboard_root_returns_html() -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "Melko Énergie" in response.text


def test_healthz_probe() -> None:
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readyz_probe() -> None:
    response = client.get("/readyz")
    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


def test_list_initial_dossiers() -> None:
    response = client.get("/api/v1/dossiers")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 3
    for item in data:
        assert item["economie_estimee_kwh"] > 0
        assert item["co2_evite_kg"] > 0


def test_list_dossiers_filtered_by_statut() -> None:
    response = client.get("/api/v1/dossiers", params={"statut": "CONFORME"})
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["statut"] == "CONFORME"


def test_create_dossier_returns_201_and_positive_savings() -> None:
    payload = {
        "client": "Copropriété Voltaire",
        "type_dossier": "CEE",
        "surface_m2": 1200.0,
        "dpe_actuel": "F",
    }
    response = client.post("/api/v1/dossiers", json=payload)
    assert response.status_code == 201
    created = response.json()

    assert len(created["id"]) == 8
    assert created["client"] == "Copropriété Voltaire"
    assert created["type_dossier"] == "CEE"
    assert created["statut"] == "EN_ATTENTE"
    assert created["surface_m2"] == 1200.0
    assert created["dpe_actuel"] == "F"
    assert created["economie_estimee_kwh"] > 0
    assert created["co2_evite_kg"] > 0

    detail_response = client.get(f"/api/v1/dossiers/{created['id']}")
    assert detail_response.status_code == 200
    assert detail_response.json() == created


def test_update_dossier_statut_patch() -> None:
    dossier_id = "7b6c04e9"
    response = client.patch(
        f"/api/v1/dossiers/{dossier_id}/statut",
        json={"statut": "CONFORME"},
    )
    assert response.status_code == 200
    updated = response.json()
    assert updated["id"] == dossier_id
    assert updated["statut"] == "CONFORME"


def test_get_and_patch_unknown_dossier_return_404() -> None:
    get_response = client.get("/api/v1/dossiers/inexistant")
    assert get_response.status_code == 404

    patch_response = client.patch(
        "/api/v1/dossiers/inexistant/statut",
        json={"statut": "CONFORME"},
    )
    assert patch_response.status_code == 404


@pytest.mark.parametrize(
    "invalid_payload",
    [
        {
            "client": "Test Surface Nulle",
            "type_dossier": "CEE",
            "surface_m2": 0,
            "dpe_actuel": "D",
        },
        {
            "client": "Test Surface Négative",
            "type_dossier": "CEE",
            "surface_m2": -50.0,
            "dpe_actuel": "E",
        },
        {
            "client": "Test DPE Invalide",
            "type_dossier": "CEE",
            "surface_m2": 100.0,
            "dpe_actuel": "Z",
        },
        {
            "client": "Test Type Inconnu",
            "type_dossier": "AUTRE",
            "surface_m2": 100.0,
            "dpe_actuel": "C",
        },
        {
            "client": "   ",
            "type_dossier": "CEE",
            "surface_m2": 100.0,
            "dpe_actuel": "C",
        },
    ],
)
def test_create_dossier_validation_422(invalid_payload: dict) -> None:
    response = client.post("/api/v1/dossiers", json=invalid_payload)
    assert response.status_code == 422

