"use client";

import { Button } from "@/components/ui/Button";
import { HudSurface } from "@/components/ui/HudSurface";
import { AddIcon, EditIcon } from "@/components/ui/icons";

export type EditToolbarProps = {
  onAddRoom?: () => void;
  onSave: () => void;
  onCancel: () => void;
  /** Why saving is refused, shown instead of saving (invalid draft). */
  saveBlockedReason?: string | null;
};

/** Top-centre toolbar of the edition mode, as in the design. */
export function EditToolbar({ onAddRoom, onSave, onCancel, saveBlockedReason = null }: EditToolbarProps) {
  return (
    <HudSurface role="toolbar" label="Mode édition du plan">
      <span className="flex items-center gap-gutter-xs px-gutter-sm text-label-lg text-primary">
        <EditIcon aria-hidden className="text-title-lg" />
        Mode édition du plan
      </span>
      <Button variant="secondary" icon={<AddIcon />} onPress={onAddRoom} isDisabled={!onAddRoom}>
        Ajouter une chambre
      </Button>
      <Button onPress={onSave} isDisabled={saveBlockedReason !== null}>
        Enregistrer
      </Button>
      <Button variant="ghost" onPress={onCancel}>
        Annuler
      </Button>
      {saveBlockedReason ? <span className="text-label-sm text-error">{saveBlockedReason}</span> : null}
    </HudSurface>
  );
}
