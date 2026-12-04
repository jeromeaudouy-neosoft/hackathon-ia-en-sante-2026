"""Listes de choix proposées dans le formulaire « Ajouter un patient ».

Chaque choix est rangé sous la colonne du modèle qu'il active (voir encodage.py),
ou sous None s'il n'active aucune famille. tests/test_risque_chute.py vérifie :
  - que chaque choix active exactement la colonne attendue ;
  - que frontend/src/app/page.tsx propose exactement les mêmes choix.
"""

ANTECEDENTS = {
    "ATCD_neuro": ("Maladie de Parkinson", "AVC ancien", "Hémiparésie", "Épilepsie", "Neuropathie"),
    "ATCD_cognitif": ("Trouble neurocognitif",),
    "ATCD_osseux": ("Ostéoporose", "Arthrose"),
    "ATCD_cardio": ("HTA", "Insuffisance cardiaque", "Fibrillation atriale", "Hypotension orthostatique"),
    "ATCD_diabete": ("Diabète",),
    "ATCD_fragilite": ("Fragilité", "Dénutrition"),
    "ATCD_sensoriel": ("Glaucome", "Surdité"),
    "ATCD_incontinence": ("Incontinence urinaire",),
}

TRAITEMENTS = {
    "Med_sedatif": ("Lorazépam", "Zopiclone"),
    "Med_hypotenseur": ("Amlodipine", "Ramipril", "Furosémide", "Bisoprolol", "Losartan", "Valsartan", "Indapamide"),
    "Med_anticoagulant": ("Apixaban", "Clopidogrel"),
    "Med_antidiabetique": ("Insuline", "Metformine"),
    "Med_neurotrope": ("Tramadol", "Prégabaline", "Lévétiracétam", "Lévodopa", "Donépézil", "Mémantine"),
    # Comptent dans le nombre de médicaments, sans classe à risque
    None: (
        "Paracétamol",
        "Vitamine D",
        "Atorvastatine",
        "Alendronate",
        "Latanoprost",
        "Tiotropium",
        "Budésonide/formotérol",
        "Époétine",
        "Compléments nutritionnels",
    ),
}

MOTIFS = {
    "Motif_chirurgie": ("Chirurgie programmée", "Prothèse de hanche ou de genou", "Arthroscopie", "Appendicectomie"),
    "Motif_infection": ("Infection urinaire", "Infection respiratoire", "Pneumonie", "Exacerbation de BPCO"),
    "Motif_malaise": ("Bilan de malaise", "Bilan de vertiges"),
    None: (
        "Décompensation cardiaque",
        "Déséquilibre glycémique",
        "Déshydratation",
        "Bilan de dénutrition",
        "Douleur aiguë",
        "Autre motif",
    ),
}

SIGNAUX = {
    "Signal_lever": (
        "Tentative de lever sans aide",
        "Tentative de transfert seul",
        "Glissement vers le bord du lit",
        "Redressement rapide au lit",
    ),
    "Signal_confusion": ("Agitation", "Désorientation", "Recherche de la sortie"),
    "Signal_malaise": ("Somnolence", "Vertiges", "Faiblesse", "Sueurs"),
    "Signal_urinaire": ("Besoin urgent d'uriner", "Urgence mictionnelle nocturne"),
}


def tous(choix: dict) -> tuple[str, ...]:
    return tuple(valeur for valeurs in choix.values() for valeur in valeurs)
