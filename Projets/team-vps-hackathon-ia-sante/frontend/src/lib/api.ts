import type { FloorPlan, MobilityProtocol, RiskLevel } from "@/lib/plan/types";

// Seul client HTTP du frontend (AGENTS.md) ; chaque piste y ajoute les fonctions typées de ses routes.
export const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, {
      ...init,
      headers: { "Content-Type": "application/json", ...init?.headers },
    });
  } catch {
    throw new Error("Impossible de joindre l’API FastAPI. Vérifiez que le serveur backend est démarré.");
  }
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.detail || `Erreur API (${response.status}).`);
  }
  return response.json() as Promise<T>;
}

// Ward snapshot, GET /api/service (backend/service/schemas.py:ServiceOut).

export type FloorOut = {
  id: number;
  name: string; // "Étage 2"
  sector: string; // "Ortho & gériatrie"
  careSetting: string; // "hospitalisation" or "domicile"
  version: number;
  layout: FloorPlan;
};

export type PatientService = {
  id: string;
  name: string;
  age: number;
  bedId: string | null; // null: active patient without a bed
  activeSince: string; // ISO date
  risk: number | null; // 0-100
  riskLevel: RiskLevel | null;
  protocoleMobilite: MobilityProtocol;
  admission: Record<string, unknown> | null;
  notes: Array<{ at: string; text: string }>;
};

export type Alerte = {
  id: number;
  seq: number;
  code: string; // "ALERT-07"
  bedId: string;
  patientId: string;
  source: "capteur" | "simulation";
  status: "active" | "resolue";
  createdAt: string; // ISO time
  resolvedAt: string | null;
  resolution: "acquittee" | "sortie" | null;
};

export type ServiceSnapshot = { floor: FloorOut; patients: PatientService[]; alerts: Alerte[] };

export function getService(): Promise<ServiceSnapshot> {
  return request<ServiceSnapshot>("/api/service");
}

// Bed assignment of an existing patient (backend/service/affectation.py).

export function affecterPatient(bedId: string, patientId: string): Promise<PatientService> {
  return request<PatientService>(`/api/lits/${encodeURIComponent(bedId)}/affectation`, {
    method: "POST",
    body: JSON.stringify({ patientId }),
  });
}

// Alerts (backend/service/alertes.py).

export function resoudreAlerte(alertId: number): Promise<Alerte> {
  return request<Alerte>(`/api/alertes/${alertId}/resolution`, { method: "POST" });
}
