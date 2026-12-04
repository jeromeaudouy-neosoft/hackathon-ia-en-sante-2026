from typing import Literal

from pydantic import BaseModel, Field

from risque_chute import choix


class Patient(BaseModel):
    """Profil d'un patient, au même format que le CSV d'entraînement."""

    id_patient: str | None = Field(default=None, examples=["N001"])
    age: int = Field(ge=0, le=120, examples=[87])
    poids: float = Field(gt=0, le=300, description="en kg", examples=[55])
    antecedents: str = Field(description="séparés par ';'", examples=["Trouble neurocognitif; ostéoporose"])
    mode_de_vie: str = Field(description="'lieu; activité'", examples=["EHPAD; dépendance importante"])
    traitements: str = Field(description="séparés par ';'", examples=["Lorazépam; furosémide"])
    presence_aidant: Literal["Non", "Visites occasionnelles", "Visites quotidiennes"]
    duree_hospitalisation: int = Field(ge=0, description="jours écoulés depuis l'admission", examples=[8])
    motif: str = Field(examples=["Infection urinaire"])
    mobilite: Literal["Autonome", "Béquilles", "Canne", "Déambulateur", "Aide humaine"]
    situation: str = Field(examples=["Tentative de lever avec désorientation"])

    def vers_ligne_csv(self) -> dict:
        """Renomme les champs avec les noms de colonnes du CSV attendus par l'encodage."""
        return {
            "Âge (ans)": self.age,
            "Poids (kg)": self.poids,
            "Antécédents médicaux": self.antecedents,
            "Mode de vie": self.mode_de_vie,
            "Traitements en cours": self.traitements,
            "Présence aidant": self.presence_aidant,
            "Durée hospitalisation écoulée (j)": self.duree_hospitalisation,
            "Motif hospitalisation": self.motif,
            "Mobilité actuelle": self.mobilite,
            "Situation simulée": self.situation,
        }


# Valeurs autorisées : les listes fermées de choix.py (aucune saisie libre)
Antecedent = Literal[choix.tous(choix.ANTECEDENTS)]
Traitement = Literal[choix.tous(choix.TRAITEMENTS)]
Motif = Literal[choix.tous(choix.MOTIFS)]
Signal = Literal[choix.tous(choix.SIGNAUX)]


class ProfilPatient(BaseModel):
    """Profil saisi à la création d'un patient dans l'application (l'âge vient de la fiche patient)."""

    poids: float = Field(gt=0, le=300, description="en kg")
    antecedents: list[Antecedent] = Field(default_factory=list, description="liste vide = aucun antécédent notable")
    mode_de_vie: str = Field(min_length=1, max_length=120, description="'lieu; activité'")
    traitements: list[Traitement] = Field(default_factory=list, description="liste vide = aucun traitement")
    presence_aidant: Literal["Non", "Visites occasionnelles", "Visites quotidiennes"]
    duree_hospitalisation: int = Field(default=0, ge=0, description="0 à l'admission")
    motif: Motif
    mobilite: Literal["Autonome", "Béquilles", "Canne", "Déambulateur", "Aide humaine"]
    situation: list[Signal] = Field(default_factory=list, description="liste vide = repos calme")

    def vers_patient(self, age: int) -> Patient:
        # Même format texte que le CSV d'entraînement : "Valeur 1; Valeur 2"
        donnees = self.model_dump()
        donnees["antecedents"] = "; ".join(self.antecedents) or "Aucun antécédent notable"
        donnees["traitements"] = "; ".join(self.traitements) or "Aucun traitement"
        donnees["situation"] = "; ".join(self.situation) or "Repos calme"
        return Patient(age=age, **donnees)


class Prediction(BaseModel):
    id_patient: str | None
    risque: float = Field(description="probabilité entre 0 et 1 d'avoir un profil de chuteur")
    niveau: Literal["faible", "modéré", "élevé"]
