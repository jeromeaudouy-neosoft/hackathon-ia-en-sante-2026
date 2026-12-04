"""Encodage des patients : copie de la partie 4 de train_model/exploration.ipynb.

Toute modification de l'encodage dans le notebook doit être reportée ici
(et le modèle réentraîné), sinon les prédictions seront fausses.
"""

import pandas as pd


def encoder_patients(patients: pd.DataFrame, colonnes: list[str]) -> pd.DataFrame:
    """Transforme des patients au format du CSV d'origine en variables numériques pour le modèle."""

    def contient(colonne, mots):
        texte = patients[colonne].str.lower()
        return texte.apply(lambda t: int(any(m in t for m in mots)))

    enc = pd.DataFrame(index=patients.index)

    # Numériques
    enc["Age"] = patients["Âge (ans)"]
    enc["Poids"] = patients["Poids (kg)"]
    enc["Duree_hospit"] = patients["Durée hospitalisation écoulée (j)"]

    # Ordinales
    enc["Aidant"] = patients["Présence aidant"].map(
        {
            "Non": 0,
            "Visites occasionnelles": 1,
            "Visites quotidiennes": 2,
        }
    )
    enc["Mobilite"] = patients["Mobilité actuelle"].map(
        {
            "Autonome": 0,
            "Béquilles": 1,
            "Canne": 1,
            "Déambulateur": 2,
            "Aide humaine": 3,
        }
    )

    # Mode de vie
    lieu = patients["Mode de vie"].str.split(";").str[0].str.strip()
    activite = patients["Mode de vie"].str.split(";").str[1].str.strip()
    enc["Vit_seul"] = (lieu == "Domicile seul").astype(int)
    enc["EHPAD"] = (lieu == "EHPAD").astype(int)
    enc["Dependance"] = activite.map(
        {
            "sportif": 0,
            "actif": 0,
            "marche quotidienne": 1,
            "activité modérée": 1,
            "activité faible": 2,
            "sédentaire": 2,
            "aide à domicile": 3,
            "aide quotidienne": 3,
            "mobilité réduite": 3,
            "dépendance importante": 4,
        }
    )

    # Antécédents
    enc["ATCD_neuro"] = contient(
        "Antécédents médicaux", ["parkinson", "avc", "hémiparésie", "épilepsie", "neuropathie"]
    )
    enc["ATCD_cognitif"] = contient("Antécédents médicaux", ["neurocognitif"])
    enc["ATCD_osseux"] = contient("Antécédents médicaux", ["ostéoporose", "arthrose"])
    enc["ATCD_cardio"] = contient("Antécédents médicaux", ["hta", "cardiaque", "fibrillation", "hypotension"])
    enc["ATCD_diabete"] = contient("Antécédents médicaux", ["diabète", "diabétique"])
    enc["ATCD_fragilite"] = contient("Antécédents médicaux", ["fragilité", "dénutrition"])
    enc["ATCD_sensoriel"] = contient("Antécédents médicaux", ["glaucome", "surdité"])
    enc["ATCD_incontinence"] = contient("Antécédents médicaux", ["incontinence"])

    # Traitements
    enc["Nb_medicaments"] = patients["Traitements en cours"].str.split(";").str.len()
    enc["Med_sedatif"] = contient("Traitements en cours", ["lorazépam", "zopiclone"])
    enc["Med_hypotenseur"] = contient(
        "Traitements en cours",
        ["amlodipine", "ramipril", "furosémide", "bisoprolol", "losartan", "valsartan", "indapamide"],
    )
    enc["Med_anticoagulant"] = contient("Traitements en cours", ["apixaban", "clopidogrel"])
    enc["Med_antidiabetique"] = contient("Traitements en cours", ["insuline", "metformine"])
    enc["Med_neurotrope"] = contient(
        "Traitements en cours", ["tramadol", "prégabaline", "lévétiracétam", "lévodopa", "donépézil", "mémantine"]
    )

    # Motif d'hospitalisation
    enc["Motif_chirurgie"] = contient(
        "Motif hospitalisation", ["chirurgie", "prothèse", "arthroscopie", "appendicectomie"]
    )
    enc["Motif_infection"] = contient("Motif hospitalisation", ["infection", "pneumonie", "bpco"])
    enc["Motif_malaise"] = contient("Motif hospitalisation", ["malaise", "vertiges"])

    # Situation simulée
    sans_tentative = patients["Situation simulée"].str.lower().str.contains("sans tentative")
    enc["Signal_lever"] = contient(
        "Situation simulée", ["tentative", "glissement", "redressement", "lever sans", "transfert"]
    ).where(~sans_tentative, 0)
    enc["Signal_confusion"] = contient("Situation simulée", ["agitation", "désorientation", "sortie"])
    enc["Signal_malaise"] = contient("Situation simulée", ["somnolence", "vertiges", "faiblesse", "sueurs"])
    enc["Signal_urinaire"] = contient("Situation simulée", ["uriner", "mictionnelle", "toilettes"])

    manquantes = enc.columns[enc.isna().any()].tolist()
    if manquantes:
        raise ValueError(f"Valeurs non reconnues dans : {manquantes}")

    return enc[colonnes]  # même ordre que pendant l'entraînement


def niveau(risque: float) -> str:
    """Seuils de démonstration, pas des seuils cliniques."""
    if risque >= 0.6:
        return "élevé"
    if risque >= 0.3:
        return "modéré"
    return "faible"
