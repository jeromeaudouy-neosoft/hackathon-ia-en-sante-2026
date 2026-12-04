import type { FloorPlan, Room } from "./types";

/** Height of a room's header band (room number, edit buttons), in plan units. */
export const ROOM_HEADER_HEIGHT = 48;
/** Zoom limits of the canvas (US 2.3). */
export const MIN_SCALE = 0.25;
export const MAX_SCALE = 2;

export type Rect = { x: number; y: number; width: number; height: number };
export type BedRect = Rect & { id: string; label: string };
export type ViewTransform = { x: number; y: number; k: number };

/** Bed label from the room number and the bed's position: ("201", 0) → "201-A". */
export function bedLabel(roomNumber: string, index: number): string {
  if (!Number.isInteger(index) || index < 0) throw new RangeError(`Invalid bed index: ${index}`);
  let letters = "";
  let n = index;
  do {
    letters = String.fromCharCode(65 + (n % 26)) + letters;
    n = Math.floor(n / 26) - 1;
  } while (n >= 0);
  return `${roomNumber}-${letters}`;
}

/** The room's beds as equal full-height slices under its header, in plan coordinates. */
export function bedRects(room: Room): BedRect[] {
  const count = room.beds.length;
  if (count === 0) return [];
  const top = room.y + ROOM_HEADER_HEIGHT;
  const height = Math.max(0, room.height - ROOM_HEADER_HEIGHT);
  const width = room.width / count;
  return room.beds.map((bed, index) => ({
    id: bed.id,
    label: bedLabel(room.number, index),
    x: room.x + index * width,
    y: top,
    width,
    height,
  }));
}

/**
 * Transform that fits the whole floor into a container of `width` x `height` pixels with
 * `padding` pixels on each side, centred: screen = plan * k + (x, y). The scale is clamped
 * to [MIN_SCALE, MAX_SCALE].
 */
export function fitTransform(plan: FloorPlan, width: number, height: number, padding = 24): ViewTransform {
  const availableWidth = Math.max(1, width - 2 * padding);
  const availableHeight = Math.max(1, height - 2 * padding);
  const fit = Math.min(availableWidth / plan.width, availableHeight / plan.height);
  const k = Math.min(MAX_SCALE, Math.max(MIN_SCALE, fit));
  return { x: (width - plan.width * k) / 2, y: (height - plan.height * k) / 2, k };
}
