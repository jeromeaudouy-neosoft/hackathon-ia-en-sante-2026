import "@/styles/globals.css";

import { notFound } from "next/navigation";
import type { ReactNode } from "react";

import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { HudSurface } from "@/components/ui/HudSurface";
import { IconButton } from "@/components/ui/IconButton";
import {
  AddIcon,
  CheckCircleIcon,
  EditIcon,
  NotificationsActiveIcon,
  SettingsIcon,
  WarningIcon,
} from "@/components/ui/icons";
import { Pill } from "@/components/ui/Pill";

// Catalogue of the UI primitives with their states (frontend/AGENTS.md: a new primitive is
// added here). Development only.
export default function UiCataloguePage() {
  if (process.env.NODE_ENV === "production") notFound();
  return (
    <main className="mx-auto flex max-w-5xl flex-col gap-section p-page-margin">
      <h1 className="font-headline text-display-lg text-primary">Primitives UI</h1>

      <Section title="Button">
        <Button>Admettre et attribuer le lit</Button>
        <Button variant="secondary" icon={<AddIcon />}>
          Ajouter une chambre
        </Button>
        <Button variant="destructive">Acquitter l’alerte</Button>
        <Button variant="ghost">Annuler</Button>
        <Button isDisabled>Enregistrer</Button>
      </Section>

      <Section title="IconButton">
        <IconButton label="Modifier le plan" icon={<EditIcon />} />
        <IconButton label="Modifier le plan (actif)" icon={<EditIcon />} isActive />
        <IconButton label="Administration" icon={<SettingsIcon />} />
        <IconButton label="Désactivé" icon={<SettingsIcon />} isDisabled />
      </Section>

      <Section title="Badge">
        <Badge variant="error" icon={<NotificationsActiveIcon />}>
          Alerte active
        </Badge>
        <Badge variant="warning" icon={<WarningIcon />}>
          Risque élevé
        </Badge>
        <Badge variant="success" icon={<CheckCircleIcon />}>
          Aucune alerte active
        </Badge>
        <Badge variant="neutral">Libre</Badge>
        <Badge variant="warning" icon={<WarningIcon />} label="Risque de chute" />
        <Badge variant="error" icon={<NotificationsActiveIcon />} label="Alerte sortie de lit" />
      </Section>

      <Section title="Pill">
        <Pill>3</Pill>
        <Pill variant="primary">Lit 201-A</Pill>
        <Pill variant="error" mono>
          ALERT-07
        </Pill>
        <Pill variant="error" mono size="lg">
          ALERT-07
        </Pill>
      </Section>

      <Section title="HudSurface">
        <div className="rounded-lg bg-primary p-gutter-lg">
          <HudSurface role="toolbar" label="Exemple">
            <IconButton label="Modifier le plan" icon={<EditIcon />} />
            <IconButton label="Administration" icon={<SettingsIcon />} />
          </HudSurface>
        </div>
      </Section>
    </main>
  );
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="flex flex-col gap-gutter-md">
      <h2 className="font-headline text-headline-md text-on-surface">{title}</h2>
      <div className="flex flex-wrap items-center gap-gutter-md">{children}</div>
    </section>
  );
}
