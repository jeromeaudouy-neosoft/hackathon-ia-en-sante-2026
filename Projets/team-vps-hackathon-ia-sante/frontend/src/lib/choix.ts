// Listes fermées partagées avec backend/risque_chute/choix.py ; les tests backend
// (test_listes_identiques_frontend_backend) vérifient qu'elles sont identiques.
// Valeurs reconnues par le modèle IA de risque de chute (backend/risque_chute/encodage.py)
// Garder synchronisé avec Antecedent dans backend/risque_chute/schemas.py (le backend refuse toute autre valeur)
export const ANTECEDENTS = [
  { famille: "Neurologique", choix: ["Maladie de Parkinson", "AVC ancien", "Hémiparésie", "Épilepsie", "Neuropathie"] },
  { famille: "Cognitif", choix: ["Trouble neurocognitif"] },
  { famille: "Osseux", choix: ["Ostéoporose", "Arthrose"] },
  {
    famille: "Cardiovasculaire",
    choix: ["HTA", "Insuffisance cardiaque", "Fibrillation atriale", "Hypotension orthostatique"],
  },
  { famille: "Métabolique", choix: ["Diabète"] },
  { famille: "Fragilité", choix: ["Fragilité", "Dénutrition"] },
  { famille: "Sensoriel", choix: ["Glaucome", "Surdité"] },
  { famille: "Urinaire", choix: ["Incontinence urinaire"] },
];
export const TRAITEMENTS = [
  { famille: "Sédatifs", choix: ["Lorazépam", "Zopiclone"] },
  {
    famille: "Antihypertenseurs / diurétiques",
    choix: ["Amlodipine", "Ramipril", "Furosémide", "Bisoprolol", "Losartan", "Valsartan", "Indapamide"],
  },
  { famille: "Anticoagulants / antiagrégants", choix: ["Apixaban", "Clopidogrel"] },
  { famille: "Antidiabétiques", choix: ["Insuline", "Metformine"] },
  {
    famille: "Neurotropes / antalgiques",
    choix: ["Tramadol", "Prégabaline", "Lévétiracétam", "Lévodopa", "Donépézil", "Mémantine"],
  },
  {
    famille: "Autres traitements",
    choix: [
      "Paracétamol",
      "Vitamine D",
      "Atorvastatine",
      "Alendronate",
      "Latanoprost",
      "Tiotropium",
      "Budésonide/formotérol",
      "Époétine",
      "Compléments nutritionnels",
    ],
  },
];
export const MOTIFS = [
  {
    famille: "Chirurgie",
    choix: ["Chirurgie programmée", "Prothèse de hanche ou de genou", "Arthroscopie", "Appendicectomie"],
  },
  {
    famille: "Infection",
    choix: ["Infection urinaire", "Infection respiratoire", "Pneumonie", "Exacerbation de BPCO"],
  },
  { famille: "Malaise", choix: ["Bilan de malaise", "Bilan de vertiges"] },
  {
    famille: "Autres",
    choix: [
      "Décompensation cardiaque",
      "Déséquilibre glycémique",
      "Déshydratation",
      "Bilan de dénutrition",
      "Douleur aiguë",
      "Autre motif",
    ],
  },
];
export const SIGNAUX = [
  {
    famille: "Lever / transfert",
    choix: [
      "Tentative de lever sans aide",
      "Tentative de transfert seul",
      "Glissement vers le bord du lit",
      "Redressement rapide au lit",
    ],
  },
  { famille: "Confusion", choix: ["Agitation", "Désorientation", "Recherche de la sortie"] },
  { famille: "Malaise", choix: ["Somnolence", "Vertiges", "Faiblesse", "Sueurs"] },
  { famille: "Urinaire", choix: ["Besoin urgent d'uriner", "Urgence mictionnelle nocturne"] },
];
export const LIEUX_DE_VIE = ["Domicile seul", "Domicile en couple", "Domicile en famille", "Domicile partagé", "EHPAD"];
export const NIVEAUX_ACTIVITE = [
  "sportif",
  "actif",
  "marche quotidienne",
  "activité modérée",
  "activité faible",
  "sédentaire",
  "aide à domicile",
  "aide quotidienne",
  "mobilité réduite",
  "dépendance importante",
];
export const PRESENCES_AIDANT = ["Non", "Visites occasionnelles", "Visites quotidiennes"];
export const MOBILITES = ["Autonome", "Béquilles", "Canne", "Déambulateur", "Aide humaine"];
