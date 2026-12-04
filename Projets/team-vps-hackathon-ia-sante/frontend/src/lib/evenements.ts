// Real-time events of the ward: the payloads of GET /api/evenements
// (backend/service/evenements.py; floor-plan-dashboard proposal, "Real-time events", D3).

export const EVENEMENT_TYPES = ["alerte.creee", "alerte.resolue", "service.modifie", "plan.modifie"] as const;

export type EvenementType = (typeof EVENEMENT_TYPES)[number];

export type Evenement = { type: EvenementType; bedId?: string; alertId?: number };

function isEvenementType(value: unknown): value is EvenementType {
  return typeof value === "string" && (EVENEMENT_TYPES as readonly string[]).includes(value);
}

/**
 * One `data:` payload of the stream as an event. Null when it is not one (broken JSON,
 * unknown type): a newer backend must not break an older page.
 */
export function parseEvenement(data: string): Evenement | null {
  let payload: unknown;
  try {
    payload = JSON.parse(data);
  } catch {
    return null;
  }
  if (typeof payload !== "object" || payload === null) return null;
  const { type, bedId, alertId } = payload as Record<string, unknown>;
  if (!isEvenementType(type)) return null;
  return {
    type,
    ...(typeof bedId === "string" ? { bedId } : {}),
    ...(typeof alertId === "number" ? { alertId } : {}),
  };
}
