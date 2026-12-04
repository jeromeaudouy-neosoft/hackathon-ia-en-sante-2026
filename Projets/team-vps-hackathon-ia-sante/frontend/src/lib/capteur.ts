// Bed sensor ("capteur de lit par Wi-Fi", folder capteur-lit/): where its own screen is served and
// which bed of the plan it watches. Local demonstration: one sensor, one bed.
export const CAPTEUR_URL = process.env.NEXT_PUBLIC_CAPTEUR_URL || "http://localhost:8765";
export const CAPTEUR_BED_ID = process.env.NEXT_PUBLIC_CAPTEUR_BED_ID || "bed-201-a";

/** Risk (0-100) from which a patient has a bed sensor: the "Priorité élevée" of the list interface. */
export const CAPTEUR_SEUIL_RISQUE = 50;

/** True when the page is shown inside a frame of another page (the plan inside the list interface). */
export function estDansUnCadre(): boolean {
  return typeof window !== "undefined" && window.self !== window.top;
}
