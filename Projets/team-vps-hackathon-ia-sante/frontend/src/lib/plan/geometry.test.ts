import { describe, expect, it } from "vitest";

import { bedLabel, bedRects, fitTransform, MAX_SCALE, MIN_SCALE, ROOM_HEADER_HEIGHT } from "./geometry";
import planDefaut from "./plan-defaut.json";
import type { FloorPlan, Room } from "./types";

const plan = planDefaut as FloorPlan;
const room203 = plan.rooms.find((room) => room.number === "203") as Room;

describe("bedLabel", () => {
  it("appends the bed letter to the room number", () => {
    expect(bedLabel("201", 0)).toBe("201-A");
    expect(bedLabel("203", 2)).toBe("203-C");
  });

  it("continues after Z", () => {
    expect(bedLabel("1", 25)).toBe("1-Z");
    expect(bedLabel("1", 26)).toBe("1-AA");
  });

  it("rejects a negative or fractional index", () => {
    expect(() => bedLabel("201", -1)).toThrow(RangeError);
    expect(() => bedLabel("201", 1.5)).toThrow(RangeError);
  });
});

describe("bedRects", () => {
  it("slices the room body into equal full-height sections", () => {
    const rects = bedRects(room203);
    expect(rects.map((rect) => rect.label)).toEqual(["203-A", "203-B"]);
    expect(rects.map((rect) => rect.id)).toEqual(["bed-203-a", "bed-203-b"]);
    expect(rects.map((rect) => rect.x)).toEqual([720, 900]);
    for (const rect of rects) {
      expect(rect.width).toBe(180);
      expect(rect.y).toBe(room203.y + ROOM_HEADER_HEIGHT);
      expect(rect.height).toBe(room203.height - ROOM_HEADER_HEIGHT);
    }
  });

  it("returns nothing for a room without beds", () => {
    expect(bedRects({ ...room203, beds: [] })).toEqual([]);
  });
});

describe("fitTransform", () => {
  it("fits the limiting dimension and centres the other", () => {
    // 1440 x 680 into 1488 x 1000 with 24 px padding: width limits, k = 1.
    const t = fitTransform(plan, 1488, 1000, 24);
    expect(t.k).toBe(1);
    expect(t.x).toBe(24);
    expect(t.y).toBe((1000 - 680) / 2);
  });

  it("clamps the scale to the zoom limits", () => {
    expect(fitTransform(plan, 100, 100).k).toBe(MIN_SCALE);
    expect(fitTransform(plan, 10000, 10000).k).toBe(MAX_SCALE);
  });
});

describe("plan-defaut.json", () => {
  it("holds seven rooms, two zones and twelve beds", () => {
    expect(plan.rooms).toHaveLength(7);
    expect(plan.zones).toHaveLength(2);
    expect(plan.rooms.flatMap((room) => room.beds)).toHaveLength(12);
  });

  it("keeps every room and zone inside the floor and on the grid", () => {
    for (const shape of [...plan.rooms, ...plan.zones]) {
      expect(shape.x + shape.width).toBeLessThanOrEqual(plan.width);
      expect(shape.y + shape.height).toBeLessThanOrEqual(plan.height);
      for (const value of [shape.x, shape.y, shape.width, shape.height]) expect(value % plan.gridSize).toBe(0);
    }
  });
});
