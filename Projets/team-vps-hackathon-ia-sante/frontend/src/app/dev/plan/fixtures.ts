import { bedRects } from "@/lib/plan/geometry";
import planDefaut from "@/lib/plan/plan-defaut.json";
import type { BedView, FloorPlan, MobilityProtocol, RiskLevel } from "@/lib/plan/types";

export const plan = planDefaut as FloorPlan;

export const bedLabels: Record<string, string> = Object.fromEntries(
  plan.rooms.flatMap((room) => bedRects(room)).map((rect) => [rect.id, rect.label]),
);

export type BedFixture = {
  occupied: boolean;
  name: string;
  riskLevel: RiskLevel | null;
  riskPercent: number | null;
  protocol: MobilityProtocol;
  alertSeq: number | null;
};

const occupant = (name: string, riskLevel: RiskLevel | null, riskPercent: number | null): BedFixture => ({
  occupied: true,
  name,
  riskLevel,
  riskPercent,
  protocol: riskLevel === "faible" ? "autonome" : "surveillance",
  alertSeq: null,
});

/** Fictional occupants, one per room as in the demo seed. */
export const initialFixtures: Record<string, BedFixture> = {
  "bed-201-a": occupant("Jeanne Moreau", "élevé", 78),
  "bed-202-a": occupant("Marcel Bernard", "élevé", 64),
  "bed-203-b": occupant("Louise Petit", "modéré", 52),
  "bed-204-a": { ...occupant("André Robert", "modéré", 38), alertSeq: 7 },
  "bed-205-b": occupant("Colette Richard", "faible", 24),
  "bed-206-c": occupant("Paul Durand", null, null),
};

export const emptyFixture: BedFixture = {
  occupied: false,
  name: "Patient fictif",
  riskLevel: "modéré",
  riskPercent: 45,
  protocol: "surveillance",
  alertSeq: null,
};

export function toBedViews(fixtures: Record<string, BedFixture>): Record<string, BedView> {
  const views: Record<string, BedView> = {};
  for (const [bedId, fixture] of Object.entries(fixtures)) {
    views[bedId] = {
      bedId,
      label: bedLabels[bedId] ?? bedId,
      occupant: fixture.occupied
        ? {
            patientId: `fixture-${bedId}`,
            name: fixture.name,
            riskLevel: fixture.riskLevel,
            riskPercent: fixture.riskPercent,
            protocol: fixture.protocol,
          }
        : null,
      alert:
        fixture.occupied && fixture.alertSeq !== null
          ? {
              alertId: fixture.alertSeq,
              code: `ALERT-${String(fixture.alertSeq).padStart(2, "0")}`,
              since: "2026-12-04T10:00:00Z",
            }
          : null,
    };
  }
  return views;
}
