"use client";

import { useEffect, useMemo, useState } from "react";

import { AssignBedDialog } from "@/components/affectation/AssignBedDialog";
import { SensorWindow } from "@/components/capteur/SensorWindow";
import { FloorPlanCanvas } from "@/components/plan/FloorPlanCanvas";
import { Button } from "@/components/ui/Button";
import { HudSurface } from "@/components/ui/HudSurface";
import { ErrorIcon } from "@/components/ui/icons";
import { affecterPatient } from "@/lib/api";
import { CAPTEUR_BED_ID, estDansUnCadre } from "@/lib/capteur";
import { buildBedViews } from "@/lib/plan/bedViews";
import { useServiceState } from "@/lib/useServiceState";

/**
 * The home page's shell (walking skeleton of plan step F5): the floor plan full-bleed from
 * the real ward snapshot. Track B builds the HUD, drawers and dialogs around it (B2-B7).
 */
export function WardShell() {
  const { floor, patients, alerts, reload, error } = useServiceState();
  const beds = useMemo(() => (floor ? buildBedViews(floor.layout, patients, alerts) : {}), [floor, patients, alerts]);
  // Local demonstration: the bed watched by the sensor opens the sensor's own screen.
  const [sensorTitle, setSensorTitle] = useState<string | null>(null);
  // A free bed asks which patient without a bed to place in it.
  const [assignBedId, setAssignBedId] = useState<string | null>(null);
  const [assignBusy, setAssignBusy] = useState(false);
  const [assignError, setAssignError] = useState<string | null>(null);
  const assign = async (patientId: string) => {
    if (assignBedId === null) return;
    setAssignBusy(true);
    setAssignError(null);
    try {
      await affecterPatient(assignBedId, patientId);
      setAssignBedId(null);
      // Shown inside the list interface: it re-reads its patients (their room changed).
      if (estDansUnCadre()) window.parent.postMessage({ type: "service.modifie" }, window.location.origin);
      await reload();
    } catch (cause) {
      setAssignError(cause instanceof Error ? cause.message : String(cause));
    } finally {
      setAssignBusy(false);
    }
  };
  const openBed = (bedId: string) => {
    if (!beds[bedId]?.occupant) {
      setAssignError(null);
      setAssignBedId(bedId);
      return;
    }
    // An occupied bed opens the patient record, which the list interface holds.
    if (estDansUnCadre()) {
      window.parent.postMessage({ type: "patient.ouvrir", patientId: beds[bedId]?.occupant?.patientId }, window.location.origin);
    }
  };
  // The fall pictogram of the bed watched by the sensor (BedCard) asks for the sensor's screen.
  const openSensor = () => {
    if (estDansUnCadre()) {
      // Shown inside the list interface: that page opens the sensor screen, at full size.
      window.parent.postMessage({ type: "capteur.ouvrir" }, window.location.origin);
      return;
    }
    const bedId = CAPTEUR_BED_ID;
    const bed = beds[bedId];
    setSensorTitle(`${bed?.occupant?.name ?? "Lit libre"} · lit ${bed?.label ?? bedId}`);
  };

  return (
    <main className="relative h-dvh w-full overflow-hidden">
      <SensorRequests onRequest={openSensor} />
      {floor ? (
        <FloorPlanCanvas
          plan={floor.layout}
          beds={beds}
          mode="consultation"
          onBedClick={openBed}
          onPlanSave={() => {}}
          onEditCancel={() => {}}
        />
      ) : null}
      {error ? (
        <div className="absolute inset-x-0 top-page-margin flex justify-center">
          <HudSurface role="region" label="Erreur">
            <ErrorIcon aria-hidden className="text-headline-md text-error" />
            <span className="text-body-md text-on-surface">{error}</span>
            <Button variant="secondary" onPress={() => void reload()}>
              Réessayer
            </Button>
          </HudSurface>
        </div>
      ) : null}
      {!floor && !error ? (
        <p className="absolute inset-0 flex items-center justify-center text-body-lg text-on-surface-variant">
          Chargement du plan…
        </p>
      ) : null}
      {sensorTitle ? <SensorWindow title={sensorTitle} onClose={() => setSensorTitle(null)} /> : null}
      {assignBedId ? (
        <AssignBedDialog
          key={assignBedId}
          bedLabel={beds[assignBedId]?.label ?? assignBedId}
          patients={patients.filter((patient) => patient.bedId === null)}
          busy={assignBusy}
          error={assignError}
          onAssign={(patientId) => void assign(patientId)}
          onClose={() => setAssignBedId(null)}
        />
      ) : null}
    </main>
  );
}

/** Listens for the sensor request of a bed card (window event "veille:capteur"). */
function SensorRequests({ onRequest }: { onRequest: () => void }) {
  useEffect(() => {
    window.addEventListener("veille:capteur", onRequest);
    return () => window.removeEventListener("veille:capteur", onRequest);
  }, [onRequest]);
  return null;
}
