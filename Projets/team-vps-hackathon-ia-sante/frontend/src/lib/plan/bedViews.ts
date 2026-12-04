import type { Alerte, PatientService } from "@/lib/api";

import { bedLabel } from "./geometry";
import type { BedView, FloorPlan } from "./types";

/** Code shown for an alert: 7 → "ALERT-07" (backend service/modeles.py:code_alerte). */
export function alertCode(seq: number): string {
  return `ALERT-${String(seq).padStart(2, "0")}`;
}

/**
 * What the canvas shows for every bed of the plan, from the ward snapshot: occupant (name,
 * risk, protocol) and active alert. Patients and alerts on beds absent from the plan are
 * ignored; every bed of the plan gets a view, empty when nobody occupies it.
 */
export function buildBedViews(plan: FloorPlan, patients: PatientService[], alerts: Alerte[]): Record<string, BedView> {
  const patientByBed = new Map(patients.filter((p) => p.bedId !== null).map((p) => [p.bedId, p]));
  const alertByBed = new Map(alerts.filter((a) => a.status === "active").map((a) => [a.bedId, a]));
  const views: Record<string, BedView> = {};
  for (const room of plan.rooms) {
    room.beds.forEach((bed, index) => {
      const patient = patientByBed.get(bed.id);
      const alert = alertByBed.get(bed.id);
      views[bed.id] = {
        bedId: bed.id,
        label: bedLabel(room.number, index),
        occupant: patient
          ? {
              patientId: patient.id,
              name: patient.name,
              riskLevel: patient.riskLevel,
              riskPercent: patient.risk,
              protocol: patient.protocoleMobilite,
            }
          : null,
        alert: alert ? { alertId: alert.id, code: alertCode(alert.seq), since: alert.createdAt } : null,
      };
    });
  }
  return views;
}
