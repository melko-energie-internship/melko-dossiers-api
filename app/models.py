"""Modèles de données et schémas de validation Pydantic pour les dossiers CEE."""

from enum import Enum

from pydantic import BaseModel, Field, field_validator


class TypeDossier(str, Enum):
    """Catégories de dossiers de conformité énergétique."""

    CEE = "CEE"
    AUDIT_REGLEMENTAIRE = "AUDIT_REGLEMENTAIRE"
    RENOVATION_THERMIQUE = "RENOVATION_THERMIQUE"


class StatutDossier(str, Enum):
    """Cycle de vie réglementaire d'un dossier."""

    EN_ATTENTE = "EN_ATTENTE"
    EN_INSTRUCTION = "EN_INSTRUCTION"
    CONFORME = "CONFORME"


class ClasseDPE(str, Enum):
    """Classes du Diagnostic de Performance Énergétique (A à G)."""

    A = "A"
    B = "B"
    C = "C"
    D = "D"
    E = "E"
    F = "F"
    G = "G"


class HealthResponse(BaseModel):
    """Réponse standard des sondes de santé Kubernetes."""

    status: str


class DossierCreate(BaseModel):
    """Payload de création d'un dossier énergétique."""

    client: str = Field(
        ...,
        min_length=2,
        max_length=120,
        description="Nom du client ou maître d'ouvrage",
        examples=["Copropriété Les Lilas"],
    )
    type_dossier: TypeDossier = Field(
        ...,
        description="Type de dispositif réglementaire ou travaux",
    )
    surface_m2: float = Field(
        ...,
        gt=0,
        le=1_000_000,
        description="Surface traitée en mètres carrés (strictement positive)",
        examples=[1250.5],
    )
    dpe_actuel: ClasseDPE = Field(
        ...,
        description="Classe DPE avant travaux (A à G)",
    )

    @field_validator("client")
    @classmethod
    def validate_client_non_blank(cls, value: str) -> str:
        """Nettoie les espaces et rejette les chaînes vides."""
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Le nom du client doit contenir au moins 2 caractères utiles.")
        return cleaned


class DossierStatutUpdate(BaseModel):
    """Payload de mise à jour du statut d'un dossier."""

    statut: StatutDossier


class Dossier(BaseModel):
    """Représentation complète d'un dossier énergétique."""

    id: str = Field(..., description="Identifiant court unique du dossier")
    client: str
    type_dossier: TypeDossier
    statut: StatutDossier
    surface_m2: float
    dpe_actuel: ClasseDPE
    economie_estimee_kwh: float = Field(
        ...,
        description="Économie annuelle estimée en kWh",
    )
    co2_evite_kg: float = Field(
        ...,
        description="Émissions annuelles évitées en kgCO2e",
    )

