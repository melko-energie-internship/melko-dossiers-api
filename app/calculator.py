"""Calculs métier d'estimation d'économies d'énergie et d'émissions de CO2 évitées."""

from app.models import ClasseDPE, TypeDossier

# Gain énergétique spécifique estimé (kWh/m²/an) selon la classe DPE initiale.
# Plus la performance initiale est dégradée (F, G), plus le gisement d'économies est élevé.
GAIN_KWH_PAR_M2_DPE: dict[ClasseDPE, float] = {
    ClasseDPE.A: 15.0,
    ClasseDPE.B: 25.0,
    ClasseDPE.C: 45.0,
    ClasseDPE.D: 70.0,
    ClasseDPE.E: 105.0,
    ClasseDPE.F: 145.0,
    ClasseDPE.G: 190.0,
}

# Pondération selon l'ampleur du dispositif réglementaire.
COEFF_TYPE_DOSSIER: dict[TypeDossier, float] = {
    TypeDossier.AUDIT_REGLEMENTAIRE: 0.65,
    TypeDossier.CEE: 1.0,
    TypeDossier.RENOVATION_THERMIQUE: 1.25,
}

# Facteur d'émission moyen retenu pour le mix énergétique du bâtiment en France (kgCO2e / kWh).
FACTEUR_CO2_KG_PAR_KWH = 0.079


def calculer_economies(
    surface_m2: float,
    dpe_actuel: ClasseDPE,
    type_dossier: TypeDossier,
) -> tuple[float, float]:
    """Calcule (economie_estimee_kwh, co2_evite_kg) à partir de la surface, du DPE et du type."""
    gain_unitaire = GAIN_KWH_PAR_M2_DPE[dpe_actuel]
    coeff_type = COEFF_TYPE_DOSSIER[type_dossier]

    economie_kwh = surface_m2 * gain_unitaire * coeff_type
    co2_evite_kg = economie_kwh * FACTEUR_CO2_KG_PAR_KWH

    return round(economie_kwh, 2), round(co2_evite_kg, 2)

