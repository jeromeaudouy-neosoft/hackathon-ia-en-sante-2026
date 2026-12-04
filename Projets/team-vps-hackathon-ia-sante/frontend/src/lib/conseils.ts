// Advice shown when a caregiver opens an alert: what the patient's history and last medication
// intakes change for whoever walks to the bed. Plain, readable rules, to be validated by the
// medical team. Demonstration data is fictional.

export type Prise = { medicament: string; heure: string };

export type FicheConseils = {
  antecedents: string[];
  /** Last known intakes, most recent first. */
  prises: Prise[];
  /** Current treatments whose intake time is not known. */
  traitements: string[];
  conseils: string[];
};

const CONSEILS_ANTECEDENTS: Record<string, string> = {
  "Trouble neurocognitif": "Désorientation possible au réveil : se présenter, parler calmement, laisser une veilleuse.",
  "Maladie de Parkinson": "Marche hésitante et blocages possibles : accompagner le lever et les premiers pas.",
  "AVC ancien": "Appuis moins sûrs : aider du côté le plus faible.",
  Hémiparésie: "Appuis moins sûrs : aider du côté le plus faible.",
  Neuropathie: "Sensibilité des pieds diminuée : chaussons fermés, sol dégagé.",
  Ostéoporose: "Os fragiles, une chute peut causer une fracture : ne pas laisser se lever seul.",
  Arthrose: "Lever douloureux et lent : laisser le temps, proposer l’aide technique.",
  "Insuffisance cardiaque": "Essoufflement possible : installer demi-assis, éviter l’effort brusque.",
  "Hypotension orthostatique":
    "Tension qui chute au lever : faire asseoir une à deux minutes au bord du lit avant de se mettre debout.",
  Diabète: "Malaise, sueurs ou confusion : contrôler la glycémie.",
  Fragilité: "Force réduite : aide humaine pour tout transfert.",
  Dénutrition: "Force réduite : aide humaine pour tout transfert.",
  Glaucome: "Vue réduite : éclairer avant de faire lever, lunettes à portée de main.",
  Surdité: "Entend mal : parler en face, vérifier l’appareil auditif.",
  "Incontinence urinaire": "Besoin d’uriner fréquent : proposer les toilettes ou le bassin.",
};

const CONSEILS_TRAITEMENTS: Array<{ medicaments: string[]; conseil: string }> = [
  {
    medicaments: ["Lorazépam", "Zopiclone"],
    conseil: "Sédatif : somnolence et équilibre diminués, accompagner tout déplacement.",
  },
  {
    medicaments: ["Furosémide", "Indapamide"],
    conseil: "Diurétique : envie d’uriner probable, proposer les toilettes sans attendre.",
  },
  {
    medicaments: ["Amlodipine", "Ramipril", "Bisoprolol", "Losartan", "Valsartan"],
    conseil: "Antihypertenseur : risque de baisse de tension au lever, lever en deux temps.",
  },
  { medicaments: ["Insuline"], conseil: "Insuline : penser à l’hypoglycémie, contrôler la glycémie." },
  {
    medicaments: ["Tramadol", "Prégabaline"],
    conseil: "Tramadol ou prégabaline : vertiges et somnolence possibles, lever accompagné.",
  },
  {
    medicaments: ["Apixaban", "Clopidogrel"],
    conseil: "Anticoagulant ou antiagrégant : en cas de chute, rechercher un saignement et signaler tout choc à la tête.",
  },
  { medicaments: ["Lévodopa"], conseil: "Lévodopa : mobilité moins bonne à distance de la prise, accompagner le lever." },
];

/** Fictional history and intakes of the demonstration patients (the seed has no admission profile). */
const DEMONSTRATION: Record<string, { antecedents: string[]; prises: Prise[] }> = {
  "p-001": {
    antecedents: ["Trouble neurocognitif", "Ostéoporose", "Hypotension orthostatique"],
    prises: [
      { medicament: "Furosémide", heure: "aujourd’hui, 14 h 00" },
      { medicament: "Ramipril", heure: "aujourd’hui, 8 h 00" },
      { medicament: "Zopiclone", heure: "hier, 21 h 30" },
    ],
  },
  "p-002": {
    antecedents: ["Maladie de Parkinson", "Incontinence urinaire"],
    prises: [
      { medicament: "Lévodopa", heure: "aujourd’hui, 12 h 00" },
      { medicament: "Lorazépam", heure: "hier, 21 h 00" },
    ],
  },
  "p-003": {
    antecedents: ["Diabète", "Arthrose"],
    prises: [
      { medicament: "Insuline", heure: "aujourd’hui, 12 h 15" },
      { medicament: "Tramadol", heure: "aujourd’hui, 8 h 00" },
    ],
  },
  "p-004": {
    antecedents: ["AVC ancien", "Fibrillation atriale"],
    prises: [
      { medicament: "Apixaban", heure: "aujourd’hui, 8 h 00" },
      { medicament: "Bisoprolol", heure: "aujourd’hui, 8 h 00" },
    ],
  },
  "p-005": {
    antecedents: ["Glaucome", "Arthrose"],
    prises: [{ medicament: "Paracétamol", heure: "aujourd’hui, 12 h 00" }],
  },
  "p-006": { antecedents: ["HTA"], prises: [{ medicament: "Amlodipine", heure: "aujourd’hui, 8 h 00" }] },
  "p-008": {
    antecedents: ["Insuffisance cardiaque"],
    prises: [{ medicament: "Furosémide", heure: "aujourd’hui, 8 h 00" }],
  },
};

function liste(valeur: unknown): string[] {
  if (Array.isArray(valeur)) return valeur.filter((element): element is string => typeof element === "string");
  if (typeof valeur === "string")
    return valeur
      .split(";")
      .map((element) => element.trim())
      .filter(Boolean);
  return [];
}

/** History, last intakes and the advice they call for, for the patient of an alert. */
export function conseilsPourAlerte(patientId: string, admission: Record<string, unknown> | null): FicheConseils {
  const demonstration = DEMONSTRATION[patientId];
  const saisis = liste(admission?.antecedents);
  const antecedents = saisis.length > 0 ? saisis : (demonstration?.antecedents ?? []);
  const prises = demonstration?.prises ?? [];
  const dejaListes = new Set(prises.map((prise) => prise.medicament));
  const traitements = liste(admission?.traitements).filter((medicament) => !dejaListes.has(medicament));

  const medicaments = [...prises.map((prise) => prise.medicament), ...traitements];
  const conseils = new Set<string>();
  for (const regle of CONSEILS_TRAITEMENTS) {
    if (regle.medicaments.some((medicament) => medicaments.includes(medicament))) conseils.add(regle.conseil);
  }
  for (const antecedent of antecedents) {
    const conseil = CONSEILS_ANTECEDENTS[antecedent];
    if (conseil) conseils.add(conseil);
  }
  return { antecedents, prises, traitements, conseils: [...conseils] };
}
