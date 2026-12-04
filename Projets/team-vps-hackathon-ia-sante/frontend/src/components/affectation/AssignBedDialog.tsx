"use client";

import { useState } from "react";

import { Button } from "@/components/ui/Button";
import type { PatientService } from "@/lib/api";

export type AssignBedDialogProps = {
  /** Label of the free bed, for example "203-A". */
  bedLabel: string;
  /** Active patients who have no bed yet. */
  patients: PatientService[];
  busy: boolean;
  error: string | null;
  onAssign: (patientId: string) => void;
  onClose: () => void;
};

/** Choice of the patient to place in a free bed of the plan. */
export function AssignBedDialog({ bedLabel, patients, busy, error, onAssign, onClose }: AssignBedDialogProps) {
  const [selected, setSelected] = useState<string | null>(patients[0]?.id ?? null);

  return (
    <div className="absolute inset-0 z-10 flex items-center justify-center bg-on-surface/40 p-page-margin" onClick={onClose}>
      <div
        role="dialog"
        aria-modal="true"
        aria-label={`Affecter un patient au lit ${bedLabel}`}
        className="flex max-h-full flex-col gap-gutter-md rounded-lg border border-outline-variant bg-surface-container-lowest p-gutter-lg"
        style={{ width: "min(30rem, 100%)" }}
        onClick={(event) => event.stopPropagation()}
      >
        <div>
          <p className="text-label-sm text-on-surface-variant uppercase">Lit {bedLabel} · libre</p>
          <h2 className="font-headline text-headline-md font-bold text-on-surface">Affecter un patient</h2>
        </div>
        {patients.length === 0 ? (
          <p className="text-body-md text-on-surface-variant">
            Tous les patients présents ont déjà un lit. Ajoutez d’abord un patient depuis « Vue d’ensemble », puis
            revenez sur le plan.
          </p>
        ) : (
          <ul className="flex min-h-0 flex-col gap-gutter-xs overflow-y-auto">
            {patients.map((patient) => (
              <li key={patient.id}>
                <label
                  className={`flex cursor-pointer items-center gap-gutter-sm rounded border p-gutter-sm ${
                    selected === patient.id ? "border-primary bg-surface-container" : "border-outline-variant"
                  }`}
                >
                  <input
                    type="radio"
                    name="patient-a-affecter"
                    checked={selected === patient.id}
                    onChange={() => setSelected(patient.id)}
                  />
                  <span className="flex flex-col">
                    <span className="text-title-lg text-on-surface">{patient.name}</span>
                    <span className="text-label-sm text-on-surface-variant">
                      {patient.age} ans · {patient.risk === null ? "risque non évalué" : `risque ${patient.risk} %`}
                    </span>
                  </span>
                </label>
              </li>
            ))}
          </ul>
        )}
        {error ? (
          <p role="alert" className="text-body-md text-error">
            {error}
          </p>
        ) : null}
        <div className="flex justify-end gap-gutter-sm">
          <Button variant="secondary" onPress={onClose}>
            {patients.length === 0 ? "Fermer" : "Annuler"}
          </Button>
          {patients.length > 0 ? (
            <Button
              isDisabled={busy || selected === null}
              onPress={() => {
                if (selected !== null) onAssign(selected);
              }}
            >
              Affecter au lit {bedLabel}
            </Button>
          ) : null}
        </div>
      </div>
    </div>
  );
}
