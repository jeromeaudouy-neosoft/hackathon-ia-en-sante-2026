import { describe, expect, it } from "vitest";

import type { Alerte, PatientService } from "@/lib/api";

import { alertCode, buildBedViews } from "./bedViews";
import planDefaut from "./plan-defaut.json";
import type { FloorPlan, RiskLevel } from "./types";

const plan = planDefaut as FloorPlan;

function patient(id: string, bedId: string | null, riskLevel: RiskLevel | null, risk: number | null): PatientService {
  return {
    id,
    name: `Patient ${id}`,
    age: 80,
    bedId,
    activeSince: "2026-12-01",
    risk,
    riskLevel,
    protocoleMobilite: riskLevel === "faible" ? "autonome" : "surveillance",
    admission: null,
    notes: [],
  };
}

function alerte(seq: number, bedId: string, status: Alerte["status"] = "active"): Alerte {
  return {
    id: 100 + seq,
    seq,
    code: alertCode(seq),
    bedId,
    patientId: "p-1",
    source: "simulation",
    status,
    createdAt: "2026-12-04T10:00:00Z",
    resolvedAt: null,
    resolution: null,
  };
}

describe("alertCode", () => {
  it("pads the sequence to two digits", () => {
    expect(alertCode(7)).toBe("ALERT-07");
    expect(alertCode(42)).toBe("ALERT-42");
    expect(alertCode(123)).toBe("ALERT-123");
  });
});

describe("buildBedViews", () => {
  it("gives every bed of the plan a view, empty when unoccupied", () => {
    const views = buildBedViews(plan, [], []);
    expect(Object.keys(views)).toHaveLength(12);
    expect(views["bed-203-b"]).toEqual({ bedId: "bed-203-b", label: "203-B", occupant: null, alert: null });
  });

  it.each([
    ["faible", 12],
    ["modéré", 45],
    ["élevé", 82],
    [null, null],
  ] as const)("shows an occupant with risk level %s", (riskLevel, risk) => {
    const views = buildBedViews(plan, [patient("p-1", "bed-201-a", riskLevel, risk)], []);
    expect(views["bed-201-a"].occupant).toEqual({
      patientId: "p-1",
      name: "Patient p-1",
      riskLevel,
      riskPercent: risk,
      protocol: riskLevel === "faible" ? "autonome" : "surveillance",
    });
  });

  it("shows active alerts with their code and ignores resolved ones", () => {
    const views = buildBedViews(
      plan,
      [patient("p-1", "bed-204-a", "élevé", 82)],
      [alerte(7, "bed-204-a"), alerte(3, "bed-201-a", "resolue")],
    );
    expect(views["bed-204-a"].alert).toEqual({ alertId: 107, code: "ALERT-07", since: "2026-12-04T10:00:00Z" });
    expect(views["bed-201-a"].alert).toBeNull();
  });

  it("ignores patients without a bed or on a bed absent from the plan", () => {
    const views = buildBedViews(
      plan,
      [patient("p-1", null, "élevé", 82), patient("p-2", "bed-999-a", "faible", 5)],
      [],
    );
    expect(Object.values(views).every((view) => view.occupant === null)).toBe(true);
    expect(views["bed-999-a"]).toBeUndefined();
  });
});
