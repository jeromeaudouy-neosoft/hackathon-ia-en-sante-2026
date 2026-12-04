import { describe, expect, it } from "vitest";

import { prioriteDuRisque } from "./priorite";

describe("prioriteDuRisque", () => {
  it("uses the thresholds of the list interface", () => {
    expect([78, 50].map(prioriteDuRisque)).toEqual(["Priorité élevée", "Priorité élevée"]);
    expect([49, 25].map(prioriteDuRisque)).toEqual(["À surveiller", "À surveiller"]);
    expect([24, 0].map(prioriteDuRisque)).toEqual(["Suivi courant", "Suivi courant"]);
  });
});
