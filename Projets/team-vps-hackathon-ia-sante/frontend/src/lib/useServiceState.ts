"use client";

import { useCallback, useEffect, useState } from "react";

import { type Alerte, type FloorOut, getService, type PatientService, type ServiceSnapshot } from "@/lib/api";
import { useEvenements } from "@/lib/useEvenements";

export type ServiceState = {
  floor: FloorOut | null; // null until the first load succeeds
  patients: PatientService[];
  alerts: Alerte[];
  reload: () => Promise<void>;
  error: string | null;
};

/**
 * Ward snapshot (GET /api/service), loaded once on mount. Step B5 also reloads it on every
 * event and reconnection of Track C's useEvenements.
 */
export function useServiceState(): ServiceState {
  const [snapshot, setSnapshot] = useState<Omit<ServiceState, "reload" | "error"> | null>(null);
  const [error, setError] = useState<string | null>(null);

  const apply = useCallback((result: Promise<ServiceSnapshot>, isCurrent: () => boolean) => {
    return result.then(
      (next) => {
        if (!isCurrent()) return;
        setSnapshot({ floor: next.floor, patients: next.patients, alerts: next.alerts });
        setError(null);
      },
      (cause: unknown) => {
        if (isCurrent()) setError(cause instanceof Error ? cause.message : String(cause));
      },
    );
  }, []);

  const reload = useCallback(() => apply(getService(), () => true), [apply]);

  // Local demonstration (the team's step B5 will own this): re-read the snapshot on every event.
  const refresh = useCallback(() => void reload(), [reload]);
  useEvenements({
    "alerte.creee": refresh,
    "alerte.resolue": refresh,
    "service.modifie": refresh,
    "plan.modifie": refresh,
    onReconnect: refresh,
  });

  useEffect(() => {
    let current = true;
    void apply(getService(), () => current);
    return () => {
      current = false;
    };
  }, [apply]);

  return {
    floor: snapshot?.floor ?? null,
    patients: snapshot?.patients ?? [],
    alerts: snapshot?.alerts ?? [],
    reload,
    error,
  };
}
