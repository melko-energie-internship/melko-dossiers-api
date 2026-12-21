"""Point d'entrée FastAPI de l'API de suivi des dossiers CEE Melko Énergie."""

from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query, status
from fastapi.responses import HTMLResponse

from app.models import (
    Dossier,
    DossierCreate,
    DossierStatutUpdate,
    HealthResponse,
    StatutDossier,
)
from app.store import store

_DASHBOARD_PATH = Path(__file__).resolve().parent / "static" / "index.html"
_DASHBOARD_HTML = _DASHBOARD_PATH.read_text(encoding="utf-8")

app = FastAPI(
    title="Melko Énergie — API Dossiers CEE",
    description=(
        "API REST légère de suivi et d'estimation des économies d'énergie "
        "et de conformité réglementaire des dossiers CEE."
    ),
    version="1.0.0",
)


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def dashboard() -> HTMLResponse:
    """Console web légère pour consulter et créer des dossiers CEE."""
    return HTMLResponse(content=_DASHBOARD_HTML)


@app.get("/healthz", response_model=HealthResponse, tags=["Sondes"])
def healthz() -> HealthResponse:
    """Sonde de vivacité (liveness probe)."""
    return HealthResponse(status="ok")


@app.get("/readyz", response_model=HealthResponse, tags=["Sondes"])
def readyz() -> HealthResponse:
    """Sonde de disponibilité (readiness probe)."""
    return HealthResponse(status="ready")


@app.get("/api/v1/dossiers", response_model=list[Dossier], tags=["Dossiers"])
def list_dossiers(
    statut: Annotated[
        StatutDossier | None,
        Query(description="Filtre optionnel sur le statut du dossier"),
    ] = None,
) -> list[Dossier]:
    """Liste les dossiers en mémoire avec filtrage optionnel par statut."""
    return store.list_dossiers(statut=statut)


@app.get("/api/v1/dossiers/{dossier_id}", response_model=Dossier, tags=["Dossiers"])
def get_dossier(dossier_id: str) -> Dossier:
    """Récupère le détail d'un dossier par son identifiant."""
    dossier = store.get_dossier(dossier_id)
    if dossier is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dossier '{dossier_id}' introuvable.",
        )
    return dossier


@app.post(
    "/api/v1/dossiers",
    response_model=Dossier,
    status_code=status.HTTP_201_CREATED,
    tags=["Dossiers"],
)
def create_dossier(payload: DossierCreate) -> Dossier:
    """Crée un nouveau dossier CEE avec calcul automatique des économies estimées."""
    return store.create_dossier(payload)


@app.patch(
    "/api/v1/dossiers/{dossier_id}/statut",
    response_model=Dossier,
    tags=["Dossiers"],
)
def update_dossier_statut(dossier_id: str, payload: DossierStatutUpdate) -> Dossier:
    """Met à jour le statut réglementaire d'un dossier existant."""
    updated = store.update_statut(dossier_id, payload.statut)
    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dossier '{dossier_id}' introuvable.",
        )
    return updated

