// Priority of a patient from its fall risk (0-100), with the thresholds and the wording of the
// list interface (src/app/suivi/page.tsx:riskLevel), so that the plan and the list say the same.

export type Priorite = "Priorité élevée" | "À surveiller" | "Suivi courant";

/** Colours of the priority tag, those of the list interface (styles.css, .risk-tag). */
export const COULEURS_PRIORITE: Record<Priorite, { fond: string; texte: string }> = {
  "Priorité élevée": { fond: "#f9eae8", texte: "#b55d52" },
  "À surveiller": { fond: "#fbf3e7", texte: "#a77b42" },
  "Suivi courant": { fond: "#eaf3ed", texte: "#558368" },
};

export function prioriteDuRisque(risk: number): Priorite {
  if (risk >= 50) return "Priorité élevée";
  return risk >= 25 ? "À surveiller" : "Suivi courant";
}
