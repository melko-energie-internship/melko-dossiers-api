"""Stockage en mémoire thread-safe et données d'exemple pré-remplies."""

from threading import Lock
from uuid import uuid4

from app.calculator import calculer_economies
from app.models import ClasseDPE, Dossier, DossierCreate, StatutDossier, TypeDossier

_SEED_DATA: list[tuple[str, str, TypeDossier, StatutDossier, float, ClasseDPE]] = [
    (
        "c3a1f8b2",
        "Résidence Les Chênes (Lyon)",
        TypeDossier.CEE,
        StatutDossier.CONFORME,
        2400.0,
        ClasseDPE.F,
    ),
    (
        "9e4d21a7",
        "Groupe Scolaire Jean Jaurès",
        TypeDossier.RENOVATION_THERMIQUE,
        StatutDossier.EN_INSTRUCTION,
        3850.0,
        ClasseDPE.G,
    ),
    (
        "7b6c04e9",
        "Entrepôt Logistique Seine-Aval",
        TypeDossier.AUDIT_REGLEMENTAIRE,
        StatutDossier.EN_ATTENTE,
        5200.0,
        ClasseDPE.E,
    ),
]


class InMemoryDossierStore:
    """Dépôt en mémoire protégé par un verrou pour les accès concurrents."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._dossiers: dict[str, Dossier] = {}
        self.reset()

    def reset(self) -> None:
        """Réinitialise le magasin avec le jeu de données d'exemple."""
        with self._lock:
            self._dossiers.clear()
            for dossier_id, client, type_dossier, statut, surface_m2, dpe in _SEED_DATA:
                economie_kwh, co2_kg = calculer_economies(surface_m2, dpe, type_dossier)
                self._dossiers[dossier_id] = Dossier(
                    id=dossier_id,
                    client=client,
                    type_dossier=type_dossier,
                    statut=statut,
                    surface_m2=surface_m2,
                    dpe_actuel=dpe,
                    economie_estimee_kwh=economie_kwh,
                    co2_evite_kg=co2_kg,
                )

    def list_dossiers(self, statut: StatutDossier | None = None) -> list[Dossier]:
        """Retourne tous les dossiers, filtrés optionnellement par statut."""
        with self._lock:
            dossiers = list(self._dossiers.values())
        if statut is not None:
            return [d for d in dossiers if d.statut == statut]
        return dossiers

    def get_dossier(self, dossier_id: str) -> Dossier | None:
        """Retourne un dossier par identifiant ou None s'il n'existe pas."""
        with self._lock:
            return self._dossiers.get(dossier_id)

    def create_dossier(self, payload: DossierCreate) -> Dossier:
        """Crée un nouveau dossier avec identifiant court et estimation énergétique."""
        economie_kwh, co2_kg = calculer_economies(
            payload.surface_m2,
            payload.dpe_actuel,
            payload.type_dossier,
        )
        with self._lock:
            dossier_id = uuid4().hex[:8]
            while dossier_id in self._dossiers:
                dossier_id = uuid4().hex[:8]

            dossier = Dossier(
                id=dossier_id,
                client=payload.client,
                type_dossier=payload.type_dossier,
                statut=StatutDossier.EN_ATTENTE,
                surface_m2=payload.surface_m2,
                dpe_actuel=payload.dpe_actuel,
                economie_estimee_kwh=economie_kwh,
                co2_evite_kg=co2_kg,
            )
            self._dossiers[dossier_id] = dossier
            return dossier

    def update_statut(self, dossier_id: str, statut: StatutDossier) -> Dossier | None:
        """Met à jour le statut d'un dossier existant, ou retourne None s'il est absent."""
        with self._lock:
            existing = self._dossiers.get(dossier_id)
            if existing is None:
                return None
            updated = existing.model_copy(update={"statut": statut})
            self._dossiers[dossier_id] = updated
            return updated


store = InMemoryDossierStore()

