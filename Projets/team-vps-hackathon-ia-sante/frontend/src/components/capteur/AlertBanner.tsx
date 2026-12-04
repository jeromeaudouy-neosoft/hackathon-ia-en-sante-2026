"use client";

import { useEffect, useMemo, useState, useSyncExternalStore } from "react";

import { resoudreAlerte } from "@/lib/api";
import { CAPTEUR_BED_ID, estDansUnCadre } from "@/lib/capteur";
import { conseilsPourAlerte } from "@/lib/conseils";
import { buildBedViews } from "@/lib/plan/bedViews";
import { useServiceState } from "@/lib/useServiceState";

import { AlertAdvice } from "./AlertAdvice";
import styles from "./capteur.module.css";
import { FallIcon } from "./FallIcon";
import { SensorWindow } from "./SensorWindow";

/**
 * Bed-exit alerts as a banner at the top of every page (mounted in the root layout): who,
 * which bed, since when, with "Acquitter" and, for the bed watched by the sensor, its screen.
 * It follows the ward snapshot, which reloads on every real-time event.
 */
export function AlertBanner() {
  const { floor, patients, alerts, reload } = useServiceState();
  // Inside a frame, the page around it already shows the banner.
  const framed = useSyncExternalStore(
    () => () => {},
    estDansUnCadre,
    () => false,
  );
  const [sensorTitle, setSensorTitle] = useState<string | null>(null);
  const [busy, setBusy] = useState<number | null>(null);
  // Kept as a copy of the alert, so the advice stays on screen after the alert is acknowledged.
  const [advice, setAdvice] = useState<{ title: string; code: string; patientId: string } | null>(null);
  const beds = useMemo(() => (floor ? buildBedViews(floor.layout, patients, alerts) : {}), [floor, patients, alerts]);

  // The list interface (/suivi) blinks the rows of the patients in alert: it is told here,
  // so that the list, the plan and this banner always show the same alerts.
  useEffect(() => {
    const patientIds = alerts.map((alert) => alert.patientId);
    (window as unknown as { __veilleAlertes?: string[] }).__veilleAlertes = patientIds;
    window.dispatchEvent(new CustomEvent("veille:alertes", { detail: patientIds }));
  }, [alerts]);

  const acknowledge = async (alertId: number) => {
    setBusy(alertId);
    try {
      await resoudreAlerte(alertId);
    } catch {
      // Already resolved from another screen: the reload below shows it.
    } finally {
      setBusy(null);
      void reload();
    }
  };

  return (
    <>
      {alerts.length > 0 && !framed ? (
        <div className={styles.bandeaux} role="alert">
          {alerts.map((alert) => {
            const bed = beds[alert.bedId];
            const title = `${bed?.occupant?.name ?? "Patient"} · lit ${bed?.label ?? alert.bedId}`;
            const since = new Date(alert.createdAt).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" });
            return (
              <div key={alert.id} className={styles.bandeau}>
                <span className={styles.picto}>
                  <FallIcon alert size={30} />
                </span>
                <button
                  type="button"
                  className={`${styles.texte} ${styles.texteBouton}`}
                  title="Voir les conseils pour ce patient"
                  onClick={() => setAdvice({ title, code: alert.code, patientId: alert.patientId })}
                >
                  <strong>Alerte sortie de lit · {title}</strong>
                  <span>
                    {alert.code} · {alert.source === "capteur" ? "capteur de lit" : "simulation"} · depuis {since}
                  </span>
                </button>
                <button
                  type="button"
                  className={styles.bouton}
                  onClick={() => setAdvice({ title, code: alert.code, patientId: alert.patientId })}
                >
                  Conseils
                </button>
                {alert.bedId === CAPTEUR_BED_ID ? (
                  <button type="button" className={styles.bouton} onClick={() => setSensorTitle(title)}>
                    Voir le capteur
                  </button>
                ) : null}
                <button
                  type="button"
                  className={styles.boutonPlein}
                  disabled={busy === alert.id}
                  onClick={() => void acknowledge(alert.id)}
                >
                  Acquitter
                </button>
              </div>
            );
          })}
        </div>
      ) : null}
      {sensorTitle ? <SensorWindow title={sensorTitle} onClose={() => setSensorTitle(null)} /> : null}
      {advice ? (
        <AlertAdvice
          title={advice.title}
          code={advice.code}
          fiche={conseilsPourAlerte(
            advice.patientId,
            patients.find((patient) => patient.id === advice.patientId)?.admission ?? null,
          )}
          onClose={() => setAdvice(null)}
        />
      ) : null}
    </>
  );
}
