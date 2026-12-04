import { describe, expect, it } from "vitest";

import { parseEvenement } from "./evenements";

describe("parseEvenement", () => {
  it("reads an alert event with its bed and alert", () => {
    expect(parseEvenement('{"type": "alerte.creee", "bedId": "bed-201-a", "alertId": 7}')).toEqual({
      type: "alerte.creee",
      bedId: "bed-201-a",
      alertId: 7,
    });
  });

  it("reads an event without bed or alert", () => {
    expect(parseEvenement('{"type": "service.modifie"}')).toEqual({ type: "service.modifie" });
  });

  it("drops fields of the wrong type", () => {
    expect(parseEvenement('{"type": "alerte.resolue", "bedId": 4, "alertId": "7"}')).toEqual({
      type: "alerte.resolue",
    });
  });

  it("ignores an unknown type, broken JSON and non-objects", () => {
    expect(parseEvenement('{"type": "autre.chose"}')).toBeNull();
    expect(parseEvenement("{")).toBeNull();
    expect(parseEvenement("null")).toBeNull();
    expect(parseEvenement('"alerte.creee"')).toBeNull();
  });
});
