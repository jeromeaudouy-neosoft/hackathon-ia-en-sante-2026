import { FallIcon } from "@/components/capteur/FallIcon";
import { Badge } from "@/components/ui/Badge";
import { CAPTEUR_BED_ID, CAPTEUR_SEUIL_RISQUE } from "@/lib/capteur";
import type { BedView, RiskLevel } from "@/lib/plan/types";
import { COULEURS_PRIORITE, prioriteDuRisque } from "@/lib/priorite";

export type BedCardProps = {
  label: string;
  view: BedView | undefined;
  selected: boolean;
  /** Undefined in edition mode: the card is not clickable. */
  onClick?: () => void;
};

const RISK_LABELS: Record<RiskLevel, string> = { faible: "faible", modéré: "modéré", élevé: "élevé" };

function riskText(level: RiskLevel | null, percent: number | null): string {
  // Same wording as the list interface when the risk is known.
  if (percent !== null) return `${prioriteDuRisque(percent)} · ${percent} %`;
  return level === null ? "Risque non évalué" : `Risque ${RISK_LABELS[level]}`;
}

function accessibleName(label: string, view: BedView | undefined): string {
  const occupant = view?.occupant;
  if (!occupant) return `Lit ${label}, libre`;
  const parts = [`Lit ${label}, occupé par ${occupant.name}`];
  if (occupant.riskPercent !== null) parts.push(prioriteDuRisque(occupant.riskPercent).toLowerCase());
  else parts.push(occupant.riskLevel ? `risque ${RISK_LABELS[occupant.riskLevel]}` : "risque non évalué");
  if (view?.alert) parts.push(`alerte ${view.alert.code}`);
  return parts.join(", ");
}

/**
 * One bed section (stub of plan step F3): the three states of the design (empty, occupied,
 * alert) and the selection ring. Track A refines it in step A1 (sizes, door, details).
 */
export function BedCard({ label, view, selected, onClick }: BedCardProps) {
  const occupant = view?.occupant ?? null;
  const alert = view?.alert ?? null;
  // The fall pictogram marks the beds that have a sensor, as in the list interface.
  const showsRisk = (occupant?.riskPercent ?? 0) >= CAPTEUR_SEUIL_RISQUE;
  // On the bed watched by the sensor, the fall pictogram opens the sensor's screen instead of the patient record.
  const hasSensor = view?.bedId === CAPTEUR_BED_ID;
  const openSensor = (event: { stopPropagation: () => void }) => {
    if (!hasSensor) return;
    event.stopPropagation();
    window.dispatchEvent(new CustomEvent("veille:capteur"));
  };
  const state = alert
    ? "animate-alert-pulse text-on-error"
    : occupant
      ? "bg-outline-variant/60 text-on-surface"
      : "bg-surface-container/65 text-on-surface-variant";

  return (
    <button
      type="button"
      onClick={onClick}
      disabled={!onClick}
      aria-label={accessibleName(label, view)}
      aria-pressed={selected}
      className={`relative flex h-full w-full flex-col justify-between p-gutter-sm text-left ${state} ${
        selected ? "ring-2 ring-primary ring-inset" : ""
      } ${onClick ? "cursor-pointer" : "cursor-default"}`}
    >
      <span className="flex items-start justify-between gap-gutter-xs">
        <span className="font-mono text-title-lg font-bold">{label}</span>
        {!alert && showsRisk ? (
          <span onClick={openSensor} title={hasSensor ? "Ouvrir l’écran du capteur" : undefined}>
            <Badge variant="warning" icon={<FallIcon size={26} />} label="Risque de chute" />
          </span>
        ) : null}
      </span>
      {alert ? (
        <span className="flex justify-center">
          <span
            role="img"
            aria-label={`Alerte sortie de lit ${alert.code}`}
            onClick={openSensor}
            className="inline-flex animate-pulse items-center justify-center rounded-lg bg-surface-container-lowest p-gutter-xs"
          >
            <FallIcon alert size={52} />
          </span>
        </span>
      ) : null}
      {occupant ? (
        <span className="flex flex-col">
          <span className="text-title-lg">{occupant.name}</span>
          {alert ? null : occupant.riskPercent === null ? (
            <span className="text-label-sm">{riskText(occupant.riskLevel, occupant.riskPercent)}</span>
          ) : (
            // Priority tag with the wording and the colours of the list interface.
            <span
              className="mt-1 self-start rounded px-gutter-xs py-0.5 text-label-sm font-bold"
              style={{
                backgroundColor: COULEURS_PRIORITE[prioriteDuRisque(occupant.riskPercent)].fond,
                color: COULEURS_PRIORITE[prioriteDuRisque(occupant.riskPercent)].texte,
              }}
            >
              {riskText(occupant.riskLevel, occupant.riskPercent)}
            </span>
          )}
        </span>
      ) : (
        <span className="flex flex-col">
          <span className="text-title-lg">Libre</span>
          <span className="text-label-sm">Cliquer pour affecter</span>
        </span>
      )}
    </button>
  );
}
