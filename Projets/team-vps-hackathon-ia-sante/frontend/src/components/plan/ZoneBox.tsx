import type { Zone } from "@/lib/plan/types";

/** A decorative zone (corridor, nurses' station, restroom, supply room; D17). */
export function ZoneBox({ zone }: { zone: Zone }) {
  const look =
    zone.kind === "couloir"
      ? "border-2 border-dashed border-outline-variant bg-surface"
      : "border-2 border-outline-variant bg-surface-container-low";
  return (
    <div
      className={`absolute flex items-center justify-center rounded-md p-gutter-sm text-center text-label-lg text-on-surface-variant uppercase ${look}`}
      style={{ left: zone.x, top: zone.y, width: zone.width, height: zone.height }}
    >
      {zone.label}
    </div>
  );
}
