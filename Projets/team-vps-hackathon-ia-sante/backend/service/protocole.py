"""Risk level and default mobility protocol of a stay (D16)."""

from typing import Literal

NiveauRisque = Literal["faible", "modéré", "élevé"]
ProtocoleMobilite = Literal["surveillance", "aide-a-deux", "autonome"]


def niveau_risque(risque_pourcent: int | float) -> NiveauRisque:
    """Level of a 0-100 risk, with the model's thresholds (risque_chute/encodage.py:niveau)."""
    if risque_pourcent >= 60:
        return "élevé"
    if risque_pourcent >= 30:
        return "modéré"
    return "faible"


def protocole_par_defaut(niveau: NiveauRisque) -> ProtocoleMobilite:
    """Protocol set at admission: a moderate or high risk raises bed-exit alerts."""
    return "autonome" if niveau == "faible" else "surveillance"
