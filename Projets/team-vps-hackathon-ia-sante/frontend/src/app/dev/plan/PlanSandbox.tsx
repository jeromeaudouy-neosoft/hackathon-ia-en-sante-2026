"use client";

import { type ReactNode, useMemo, useRef, useState } from "react";

import { FloorPlanCanvas, type FloorPlanCanvasHandle } from "@/components/plan/FloorPlanCanvas";
import type { MobilityProtocol, RiskLevel } from "@/lib/plan/types";

import { bedLabels, type BedFixture, emptyFixture, initialFixtures, plan, toBedViews } from "./fixtures";

const RISK_OPTIONS: Array<RiskLevel | "aucun"> = ["aucun", "faible", "modéré", "élevé"];
const PROTOCOLS: MobilityProtocol[] = ["surveillance", "aide-a-deux", "autonome"];

/** Canvas with fixture beds and toggles; every canvas callback is logged. */
export function PlanSandbox() {
  const canvasRef = useRef<FloorPlanCanvasHandle>(null);
  const [fixtures, setFixtures] = useState<Record<string, BedFixture>>(initialFixtures);
  const [bedId, setBedId] = useState("bed-201-a");
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [editing, setEditing] = useState(false);
  const [log, setLog] = useState<string[]>([]);

  const beds = useMemo(() => toBedViews(fixtures), [fixtures]);
  const fixture = fixtures[bedId] ?? emptyFixture;
  const record = (line: string) =>
    setLog((lines) => [`${new Date().toLocaleTimeString("fr-FR")} ${line}`, ...lines].slice(0, 30));
  const update = (change: Partial<BedFixture>) =>
    setFixtures((all) => ({ ...all, [bedId]: { ...fixture, ...change } }));

  return (
    <div className="flex h-dvh flex-col">
      <div className="flex flex-wrap items-center gap-gutter-md border-b border-outline-variant bg-surface-container-lowest p-gutter-sm text-label-lg">
        <strong className="font-headline text-title-lg text-primary">Bac à sable du plan</strong>
        <Control label="Lit">
          <select value={bedId} onChange={(event) => setBedId(event.target.value)}>
            {Object.entries(bedLabels).map(([id, label]) => (
              <option key={id} value={id}>
                {label}
              </option>
            ))}
          </select>
        </Control>
        <Control label="Occupé">
          <input type="checkbox" checked={fixture.occupied} onChange={(e) => update({ occupied: e.target.checked })} />
        </Control>
        <Control label="Risque">
          <select
            value={fixture.riskLevel ?? "aucun"}
            onChange={(event) => {
              const value = event.target.value as RiskLevel | "aucun";
              const percent = { aucun: null, faible: 18, modéré: 45, élevé: 82 }[value];
              update({ riskLevel: value === "aucun" ? null : value, riskPercent: percent });
            }}
          >
            {RISK_OPTIONS.map((option) => (
              <option key={option}>{option}</option>
            ))}
          </select>
        </Control>
        <Control label="Protocole">
          <select
            value={fixture.protocol}
            onChange={(event) => update({ protocol: event.target.value as MobilityProtocol })}
          >
            {PROTOCOLS.map((option) => (
              <option key={option}>{option}</option>
            ))}
          </select>
        </Control>
        <Control label="Alerte">
          <input
            type="checkbox"
            checked={fixture.alertSeq !== null}
            onChange={(event) => update({ alertSeq: event.target.checked ? 12 : null })}
          />
        </Control>
        <Control label="Tiroir ouvert (20 %)">
          <input type="checkbox" checked={drawerOpen} onChange={(e) => setDrawerOpen(e.target.checked)} />
        </Control>
        <Control label="Mode édition">
          <input type="checkbox" checked={editing} onChange={(e) => setEditing(e.target.checked)} />
        </Control>
        <button type="button" className="underline" onClick={() => canvasRef.current?.centerOnBed(bedId)}>
          centerOnBed
        </button>
        <button type="button" className="underline" onClick={() => canvasRef.current?.resetView()}>
          resetView
        </button>
      </div>
      <div className="flex min-h-0 flex-1">
        <div className={drawerOpen ? "w-1/5" : "w-full"}>
          <FloorPlanCanvas
            ref={canvasRef}
            plan={plan}
            beds={beds}
            mode={editing ? "edition" : "consultation"}
            selectedBedId={drawerOpen ? bedId : null}
            idleResetPaused={drawerOpen}
            onBedClick={(id) => {
              record(`onBedClick(${id})`);
              setBedId(id);
            }}
            onPlanSave={(saved) => record(`onPlanSave(${saved.rooms.length} chambres)`)}
            onEditCancel={() => {
              record("onEditCancel()");
              setEditing(false);
            }}
          />
        </div>
        {drawerOpen ? (
          <aside className="w-4/5 border-l border-outline-variant bg-surface-container-lowest p-gutter-lg">
            <p className="text-title-lg">Tiroir (80 %) : lit {bedLabels[bedId]}</p>
          </aside>
        ) : null}
      </div>
      <ol
        aria-label="Journal des callbacks"
        className="h-24 overflow-auto border-t border-outline-variant bg-surface-container-lowest p-gutter-sm font-mono text-mono-md"
      >
        {log.map((line, index) => (
          <li key={`${index}-${line}`}>{line}</li>
        ))}
      </ol>
    </div>
  );
}

function Control({ label, children }: { label: string; children: ReactNode }) {
  return (
    <label className="flex items-center gap-gutter-xs">
      {label}
      {children}
    </label>
  );
}
