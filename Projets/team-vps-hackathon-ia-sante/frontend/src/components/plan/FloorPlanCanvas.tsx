"use client";

import { type Ref, useImperativeHandle, useLayoutEffect, useRef, useState } from "react";

import { fitTransform, type ViewTransform } from "@/lib/plan/geometry";
import type { BedView, FloorPlan } from "@/lib/plan/types";

import { EditToolbar } from "./EditToolbar";
import { RoomBox } from "./RoomBox";
import { ZoneBox } from "./ZoneBox";

// Contract of the canvas (floor-plan-dashboard proposal, specs/architecture.md). Shared:
// change these two types only additively or with every track's agreement.
export type FloorPlanCanvasProps = {
  plan: FloorPlan;
  beds: Record<string, BedView>; // by bedId; a bed missing here renders empty
  mode: "consultation" | "edition"; // the shell's pencil toggles it (US 1.1)
  selectedBedId?: string | null; // inset ring while its drawer is open
  onBedClick: (bedId: string) => void; // consultation mode only
  onPlanSave: (plan: FloorPlan) => void; // edition mode, "Enregistrer"
  onEditCancel: () => void; // edition mode, "Annuler"
  idleResetMs?: number; // US 2.3, default 15000, countdown shown in the zoom HUD
  idleResetPaused?: boolean; // true while a drawer or dialog is open; always paused in edition mode
  ref?: Ref<FloorPlanCanvasHandle>;
};

export type FloorPlanCanvasHandle = {
  centerOnBed: (bedId: string) => void; // animated; applied after pending container resizes
  resetView: () => void; // fit the whole floor into the container
};

/**
 * Stub canvas of plan step F3: static positioned elements honouring every prop, fitted to
 * its container. Pan, zoom, `centerOnBed`, the idle reset (A2), alert visuals (A3) and the
 * editor (A4) come with Track A.
 */
export function FloorPlanCanvas({
  plan,
  beds,
  mode,
  selectedBedId = null,
  onBedClick,
  onPlanSave,
  onEditCancel,
  ref,
}: FloorPlanCanvasProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const [view, setView] = useState<ViewTransform | null>(null);

  useImperativeHandle(ref, () => ({ centerOnBed: () => {}, resetView: () => {} }), []);

  useLayoutEffect(() => {
    const container = containerRef.current;
    if (!container) return;
    const fit = () => setView(fitTransform(plan, container.clientWidth, container.clientHeight));
    fit();
    const observer = new ResizeObserver(fit);
    observer.observe(container);
    return () => observer.disconnect();
  }, [plan]);

  const editing = mode === "edition";

  return (
    <div ref={containerRef} className="relative h-full w-full overflow-hidden bg-surface-container-low">
      <div
        className="absolute top-0 left-0 origin-top-left"
        style={{
          width: plan.width,
          height: plan.height,
          // Hidden until the container is measured (the server render has no size).
          visibility: view ? "visible" : "hidden",
          transform: view ? `translate(${view.x}px, ${view.y}px) scale(${view.k})` : undefined,
        }}
      >
        <div className="absolute inset-0 rounded-lg border-2 border-outline-variant bg-surface-container-lowest" />
        {plan.zones.map((zone) => (
          <ZoneBox key={zone.id} zone={zone} />
        ))}
        {plan.rooms.map((room) => (
          <RoomBox
            key={room.id}
            room={room}
            beds={beds}
            selectedBedId={selectedBedId}
            onBedClick={editing ? undefined : onBedClick}
          />
        ))}
      </div>
      {editing ? (
        <div className="pointer-events-none absolute inset-x-0 top-gutter-md flex justify-center">
          <EditToolbar onSave={() => onPlanSave(plan)} onCancel={onEditCancel} />
        </div>
      ) : null}
    </div>
  );
}
