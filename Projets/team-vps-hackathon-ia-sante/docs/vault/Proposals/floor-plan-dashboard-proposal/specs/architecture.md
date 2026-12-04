---
type: proposal-architecture
date: 2026-12-04
tags: [proposal, architecture]
ai-first: true
proposal: "[[Proposals/floor-plan-dashboard-proposal/description|floor-plan-dashboard-proposal]]"
---
# Architecture

## For future agent

Technical architecture of the floor-plan-dashboard proposal (Phase 1, POC), written on
2026-12-04 and revised the same day against the developer's Stitch design
(`resources/stitch-abstract-floorplan.md`, `audits/2026-12-04-stitch-design-review.md`). It
fixes the screen layout and who owns each area among the three tracks (canvas, interface,
alerts; D4), the canvas contract (types, component props), the design tokens, the backend data model,
the HTTP API and the real-time events. Decisions are cited as `Dn` from `decisions.md`.
Phase 2 architecture is only sketched in `decisions.md` (D13).

## Lexicon

| Term | Meaning |
|---|---|
| Floor plan (plan d'étage) | Geometry of one floor: its size, a snapping grid, its rooms and its decorative zones. Stored as one JSON document per floor (D6) |
| Room (chambre) | Rectangle on the floor plan with a number (`201`), shown as `ROOM 201`, a door side, split into one or more bed sections |
| Zone | Labelled rectangle without beds: corridor, nurses' station, restroom, supply room (D17) |
| Bed section (section de lit) | Full-height vertical slice of a room standing for one bed. Stable `id`, label derived from position: room number plus letter (`201-A`) (D6) |
| Bed view (état de lit) | What the canvas displays for one bed: empty or occupied, occupant name, risk level and percentage, active alert code. Computed in the browser from the ward snapshot |
| Ward snapshot | `GET /api/service` response: the floor, its active patients with their bed, and active alerts. The browser re-reads it after every real-time event (D3) |
| Mobility protocol (protocole de mobilité) | Staff instruction per stay: `surveillance`, `aide-a-deux` or `autonome`; the first two raise bed-exit alerts (D16) |
| Stage | The `<div>` holding the plan, moved and scaled by a CSS transform (D1) |
| HUD | The floating controls over the plan (frosted-glass surfaces), as in the design |
| Canvas track (Track A) | The developer's work: everything inside `frontend/src/components/plan/`, and the plan-saving route |
| Interface track (Track B) | Second developer: the shell, drawers, dialogs, forms, and the routes behind them |
| Alerts track (Track C) | Third developer: the sensor-triggered alert pipeline, its routes, the event stream, and the browser's event subscription and beep |
| Shell | The home page around the canvas: HUD areas, drawers and dialogs |

## Overview

```
browser
  src/app/page.tsx (shell, interface track)
    ├─ useServiceState() ──GET /api/service─────────────────┐
    │     └─ EventSource /api/evenements (re-read on event)   │
    ├─ buildBedViews(plan, patients, alerts) → BedView map    │
    ├─ <FloorPlanCanvas plan beds mode ... /> (canvas track)  │
    ├─ HUD: header, search + icon buttons, legend + simulate  │
    │       + sound, floor selector                           │
    ├─ <PatientDrawer> 80 % (profile, documents, alerts tabs) │
    └─ dialogs: <AdmissionDialog>, <AdminDialog>              │
                                                              ▼
backend (FastAPI, one process)
  main.py ── includes ── service/ (new): plan, admission, alertes, evenements, documents
           └─ risque_chute/ (model, unchanged)
  PostgreSQL: facilities, patients, patient_profiles (existing)
              floors, bed_assignments, alerts, patient_documents (new, create_all)
```

## Screen layout (from the design)

| Area | Content in Phase 1 | Owner |
|---|---|---|
| Top left HUD | Brand, floor badge ("Étage 2 · Ortho & gériatrie" from the floor's name and sector), ward summary ("5 occupés · 3 libres · 1 alerte") | interface |
| Top right HUD | Search field with results dropdown (US 2.4), hidden while a drawer is open; icon buttons pencil (edit mode) and gear (admin dialog) | interface |
| Top centre (edit mode) | Edit toolbar: "Mode édition du plan", "Ajouter une chambre", "Enregistrer", "Annuler" | canvas |
| Plan | The stage: floor, zones, rooms, bed sections, edit handles and grid | canvas |
| Bottom left HUD | Legend (occupé, libre, risque de chute, alerte), "Simuler une alerte" button, sound toggle | interface |
| Bottom right HUD, upper | Floor selector: one button per floor, only the current one enabled (US 2.2 mock) | interface |
| Bottom right HUD, lower | Zoom out, zoom percentage, zoom in, "Recentrer", idle-reset countdown | canvas |
| Right 80 % | Patient drawer, admitted-patients list in Phase 2 | interface |
| Centre | Admission dialog, admin dialog, discharge confirmation | interface |

Later-phase elements of the design (home care toggle, AI briefing, patient list button, LLM
chat tab, intercom, LLM cards, Mistral key, RAG, multi-floor builder) are not rendered in
Phase 1 (D18).

## Frontend layout and ownership (D4, D5, D14)

| Path | Owner | Content |
|---|---|---|
| `src/lib/plan/types.ts` | **shared**: changes need all tracks' agreement | `FloorPlan`, `Room`, `Zone`, `BedSection`, `BedView`, `RiskLevel`, `MobilityProtocol` |
| `src/lib/plan/plan-defaut.json` | shared | The default floor plan, identical to the backend seed (test-checked) |
| `src/lib/plan/geometry.ts` | canvas | `bedLabel`, `snap`, `bedRects`, `validatePlan`, `fitTransform` (pure, Vitest) |
| `src/lib/plan/bedViews.ts` | interface | `buildBedViews(plan, patients, alerts)` (pure, Vitest) |
| `src/components/ui/**` | **shared**: changes need all tracks' agreement | Domain-free UI primitives over React Aria Components, styled with Tailwind (D14) |
| `src/styles/tokens.css` | shared | The design's tokens as a Tailwind `@theme` (below) |
| `src/app/dev/ui/page.tsx` | interface | Primitive catalogue; `notFound()` in production |
| `src/components/plan/**` | canvas | `FloorPlanCanvas` and its internals: stage, zoom, rooms, bed cards, editor, zoom HUD, edit toolbar |
| `src/app/dev/plan/page.tsx` | canvas | Sandbox: canvas with fixtures and state toggles; `notFound()` in production |
| `src/app/page.tsx` | interface | New home page: the shell |
| `src/components/{shell,patient,alertes,admin,admission}/**` | interface | Feature components: HUD areas, drawer and tabs, alert cards, admin dialog, admission dialog |
| `src/lib/api.ts` | shared, additive | `request` helper (moved out of the old page); each track adds the typed functions of its routes |
| `src/lib/useServiceState.ts` | interface | Snapshot loading; reloads on every event of `useEvenements` |
| `src/lib/useEvenements.ts` | alerts | `EventSource` on `/api/evenements`: reconnection, per-type callbacks, `onReconnect` |
| `src/lib/alertSound.ts` | alerts | Web Audio beep, unlock on first gesture, `useAlertSound()` with the mute state (D10) |
| `src/lib/choix.ts` | interface | Closed choice lists shared with `backend/risque_chute/choix.py` (moved out of the old page) |
| `src/app/suivi/page.tsx` | interface | The current app, moved unchanged (D5) |
| `styles.css` | interface | Old global CSS, kept for `/suivi` only |

New files use LF line endings; only the moved `suivi/page.tsx` keeps CRLF.

## Backend layout and ownership (D4)

| Path | Owner | Content |
|---|---|---|
| `backend/db.py` | shared (foundation) | `Base`, `engine`, `SessionLocal`, `get_session`, and the original tables `Facility`, `Patient`, `PatientProfile` (moved out of `main.py` in step F4 so `service/` can query patients without importing `main`) |
| `backend/service/modeles.py`, `schemas.py` | shared, additive | Table definitions and Pydantic schemas; a track adds its own, never changes another's without agreement |
| `backend/service/router.py` | shared, additive | Includes each module's `APIRouter` |
| `backend/service/protocole.py` | shared (foundation) | `niveau_risque` (the model's thresholds on a 0-100 risk) and `protocole_par_defaut` (D16) |
| `backend/service/demo.py` | shared, additive | `seed_service` (demo floor and beds) and `vider_service` (reset); each track adds its tables' cleanup |
| `backend/service/etat.py` | interface (foundation) | `GET /api/service` snapshot |
| `backend/service/plan.py` | canvas | `PUT /api/etages/{id}/plan`, plan validation |
| `backend/service/admission.py`, `patients.py`, `documents.py`, `export.py` | interface | Admission and evaluation, profile, notes, discharge, documents, CSV export |
| `backend/service/alertes.py`, `capteurs.py` | alerts | `declencher_alerte` (D9), sensor and simulator endpoints, resolution, history, `resoudre_alertes_patient` (called by the discharge route) |
| `backend/service/evenements.py` | alerts (stub in foundation) | `publier(event)` and the `GET /api/evenements` stream (D3) |
| `scripts/capteur_simule.py` | alerts | Command-line stand-in for the under-bed sensor |

## Canvas contract

```ts
// src/lib/plan/types.ts
export type RiskLevel = "faible" | "modéré" | "élevé";          // risque_chute/encodage.py:niveau
export type MobilityProtocol = "surveillance" | "aide-a-deux" | "autonome"; // D16
export type Side = "top" | "bottom" | "left" | "right";

export type BedSection = { id: string };                          // label: bedLabel(room.number, index)
export type Room = {
  id: string;
  number: string;                                                  // "201", shown as "ROOM 201"
  x: number; y: number; width: number; height: number;             // plan units, multiples of gridSize
  door: Side;                                                      // wall drawn with the door arc
  beds: BedSection[];                                              // ordered, length >= 1
};
export type Zone = {
  id: string;
  kind: "couloir" | "poste-de-soins" | "sanitaires" | "reserve" | "autre";
  label: string;                                                   // "Poste de soins"
  x: number; y: number; width: number; height: number;
};
export type FloorPlan = {
  width: number; height: number; gridSize: number;                 // plan units (1 unit = 1 px at scale 1)
  zones: Zone[];
  rooms: Room[];
};

export type BedView = {
  bedId: string;
  label: string;                                                   // "201-A"
  occupant: null | {
    patientId: string;
    name: string;                                                  // full name, shown on the card
    riskLevel: RiskLevel | null;                                   // null: risk not computed
    riskPercent: number | null;
    protocol: MobilityProtocol;
  };
  alert: null | { alertId: number; code: string; since: string };  // "ALERT-07", ISO time
};
```

```ts
// src/components/plan/FloorPlanCanvas.tsx
export type FloorPlanCanvasProps = {
  plan: FloorPlan;
  beds: Record<string, BedView>;          // by bedId; a bed missing here renders empty
  mode: "consultation" | "edition";       // the shell's pencil toggles it (US 1.1)
  selectedBedId?: string | null;          // inset ring while its drawer is open
  onBedClick: (bedId: string) => void;    // consultation mode only
  onPlanSave: (plan: FloorPlan) => void;  // edition mode, "Enregistrer" (edit toolbar, canvas-owned)
  onEditCancel: () => void;               // edition mode, "Annuler"
  idleResetMs?: number;                   // US 2.3, default 15000, countdown shown in the zoom HUD
  idleResetPaused?: boolean;              // true while a drawer or dialog is open; always paused in edition mode
};
export type FloorPlanCanvasHandle = {
  centerOnBed: (bedId: string) => void;   // animated; applied after pending container resizes
  resetView: () => void;                  // fit the whole floor into the container
};
```

Rules of the contract:

- **The canvas fills its container** and follows its size (`ResizeObserver`). The shell
  shrinks the container to the left 20 % when the drawer opens (US 4.1); the canvas refits.
  `centerOnBed` called right after opening the drawer centres the bed in the narrowed
  container, at a scale between 0.32 and 0.65 as in the design.
- **The canvas renders all plan visuals**: zones, rooms with header and door, bed cards in
  their three states (below), selection ring, edit grid and handles, the edit toolbar and
  the zoom HUD. It plays no sound (D10).
- **Bed card anatomy** (design): bed code top left in Source Code Pro bold; top right a
  44 px circular badge (risk: `warning-container` with a warning icon, for `modéré` and
  `élevé`; alert: `error-container` with a bell); occupant name and "Risque élevé · 82 %"
  at the bottom; empty cards show "Libre" and "Cliquer pour admettre"; an alert card
  pulses between `error` and `on-error-container` (1.1 s) with a centred `ALERT-XX` pill.
  Badges and pills are the `ui/Badge` and `ui/Pill` primitives.
- **In edition mode the canvas owns its draft**: it copies `plan`, edits the copy, and hands
  the result to `onPlanSave`; it refuses (with a message) removing a bed section whose
  `BedView` has an occupant. The shell persists, and on a 409 from the server reloads the
  snapshot.
- **The stub** (foundation step) implements these props with static positioned elements:
  zones, rooms, equal bed sections, labels, occupancy colours, a plain risk circle and alert
  pill, clicks. `centerOnBed` and `resetView` exist and do nothing; `mode="edition"` shows
  only the edit toolbar.

## Default floor plan (US 2.1, D17)

`plan-defaut.json` (frontend) and the backend seed hold the same document: floor 1040 x 680
plan units, `gridSize` 20, geometry after the design, bed mix after US 2.1.

| Room | Position (x, y) | Size (w x h) | Door | Beds |
|---|---|---|---|---|
| 201 | 0, 0 | 340 x 260 | bottom | 201-A |
| 202 | 340, 0 | 340 x 260 | bottom | 202-A, 202-B |
| 203 | 680, 0 | 360 x 260 | bottom | 203-A, 203-B, 203-C |
| 204 | 120, 420 | 300 x 260 | top | 204-A |
| 205 | 420, 420 | 300 x 260 | top | 205-A, 205-B |
| 206 | 720, 420 | 320 x 260 | top | 206-A, 206-B, 206-C |

| Zone | Kind | Position (x, y) | Size (w x h) |
|---|---|---|---|
| Couloir | `couloir` | 220, 260 | 820 x 160 |
| Poste de soins | `poste-de-soins` | 0, 260 | 220 x 160 |
| Sanitaires PMR | `sanitaires` | 0, 420 | 120 x 120 |
| Réserve | `reserve` | 0, 540 | 120 x 140 |

Seeded bed ids are `bed-<number>-<letter>` in lower case (`bed-203-c`). The demo seed places
its six active patients in six of these twelve beds.

## Design tokens and component layers (D14)

`src/styles/tokens.css` declares the "WardWatch" tokens as a Tailwind v4 `@theme`, with the
design's names (values in `resources/stitch-abstract-floorplan.md`): colours (`primary`,
`primary-container`, `secondary`, `secondary-container`, `error`, `error-container`,
`on-error-container`, `warning`, `warning-container`, `on-warning-container`, `success`,
`success-container`, the `surface-container-*` scale, `on-surface`, `on-surface-variant`,
`outline`, `outline-variant`), fonts (`font-headline` Archivo, `font-body` Commissioner,
`font-mono` Source Code Pro), text sizes (`text-display-lg` to `text-label-sm`,
`text-mono-md`), radii (`rounded-sm` 4 to `rounded-xl` 24), spacing (`gutter-xs` to
`gutter-xl`, `section`, `page-margin`), motion (`duration-state-change` 120 ms,
`duration-surface-enter` 250 ms, `duration-surface-exit` 150 ms with their easings) and the
`alert-pulse` keyframes. The design's `light-` prefix is dropped (light theme only).

Plan states map to tokens: occupied `bg-primary text-on-primary`, empty
`bg-surface-container/65 text-on-surface-variant`, risk badge `bg-warning-container
text-on-warning-container`, alert `animate-alert-pulse` plus `bg-error-container` pill,
selection `ring-2 ring-inset ring-primary`, HUD `bg-surface-container-lowest/85
backdrop-blur-md border border-outline-variant rounded-lg`.

Imports go downwards only: `app/` pages → feature components → `components/ui/`
primitives → `react-aria-components`; any layer may use `src/lib/`. The canvas is a feature
component (`components/plan/`) and reuses primitives for its toolbars (`Button`,
`IconButton`, `HudSurface`) and badges (`Badge`, `Pill`), so the plan, the drawer and the
later patient list share one look (US 5.2 "harmonisé").

## Backend data model (D6, D7, D16)

Existing tables are unchanged. New tables, created by `Base.metadata.create_all`:

| Table | Columns | Notes |
|---|---|---|
| `floors` | `id` int pk, `name` str ("Étage 2"), `sector` str ("Ortho & gériatrie"), `care_setting` str (`hospitalisation` or `domicile`), `layout` JSON (the `FloorPlan` document), `version` int | Seeded with one floor and the default plan when empty |
| `bed_assignments` | `bed_id` str pk, `patient_id` str unique, FK `patients.id` | One patient per bed, one bed per patient |
| `alerts` | `id` int pk, `seq` int unique, `bed_id` str, `patient_id` str FK, `source` (`capteur`, `simulation`), `status` (`active`, `resolue`), `created_at`, `resolved_at`, `resolution` (`acquittee`, `sortie`, null) | Code shown: `ALERT-{seq:02d}`; next `seq` = max + 1 |
| `patient_documents` | `id` uuid pk, `patient_id` FK, `filename`, `content_type`, `size`, `data` bytes, `uploaded_at` | PDF, PNG, JPEG, WebP, plain text; <= 10 MB |

Current episode JSON (in `patients.episodes[-1]`) gains:

- `admission`: the US 3.1 answers, grouped as in the design: *démographie et séjour*
  (`identifiant` such as `PT-2099`, `sexe` `femme` or `homme`, `age`, `poids`, `motif` from
  the closed list `MOTIFS`, `dureeHospitalisation`), *profil clinique* (`mobilite` from
  `MOBILITES`, `chutes12Mois` `0`, `1` or `2+`, `antecedents` from `ANTECEDENTS`,
  `historiqueMedical` free text, `traitements` tags from `TRAITEMENTS`), *cadre de vie* (`modeDeVie`
  `{lieu, activite}` from `LIEUX_DE_VIE` and `NIVEAUX_ACTIVITE`, `presenceAidant` from
  `PRESENCES_AIDANT`, `environnementDomicile` multi-choice: Escaliers, Tapis, Éclairage
  nocturne insuffisant, Barres d'appui, Téléassistance, Aucun), and the pre-filled
  `numeroLit`, `secteur`, `lieuPriseEnCharge`.
- `risk` (0-100, existing), `riskLevel` (`niveau` of the model).
- `protocoleMobilite` and `protocoleManuel` (D16).
- `notes`: list of `{at, text}` clinical notes, newest last.

`Patient.name` holds the full name and `Patient.room` the room label (`ROOM 201`), so the
`/suivi` page keeps working on new patients. `seed_demo` and `POST /api/demo/reset` also
clear and reseed the new tables (children before parents).

## HTTP API (new routes, `backend/service/`)

| Method and path | Purpose | Story |
|---|---|---|
| `GET /api/service` | Ward snapshot: `{floor: {id, name, sector, careSetting, version, layout}, patients: [active patients with bedId, name, risk, riskLevel, protocoleMobilite, admission, notes], alerts: [active alerts]}` | 2.2 |
| `PUT /api/etages/{id}/plan` | Save the layout: body `{version, layout}`; 409 on stale version or removed occupied bed; 422 on invalid geometry | 1.2 |
| `POST /api/lits/{bed_id}/admission/evaluation` | Compute risk and default protocol from an admission body without saving | 3.2 |
| `POST /api/lits/{bed_id}/admission` | Create patient, episode and assignment, compute risk and protocol; 409 if the bed is occupied or an active patient has the same identifier | 3.1, 3.2 |
| `PUT /api/patients/{id}/admission` | Update the admission answers and protocol, recompute risk (protocol kept if set by hand) | 4.2 |
| `POST /api/patients/{id}/notes` | Append a clinical note `{text}` | 4.2 |
| `POST /api/patients/{id}/sortie` | Discharge: archive the patient, free the bed, resolve its active alerts (`sortie`) | 3.3 |
| `GET /api/patients/{id}/alertes` | Active and past alerts of the patient | 4.2 |
| `POST /api/alertes/{id}/resolution` | Acknowledge an alert (`acquittee`) | 5.3 |
| `POST /api/capteurs/sortie-lit` | Sensor event `{bedId}`; optional `X-API-Key` (D9) | 5.1 |
| `POST /api/admin/simulation/sortie-lit` | Same pipeline, `source=simulation`, no key; `bedId` optional (D9) | 5.4 |
| `GET /api/evenements` | SSE stream (D3) | 5.1 |
| `GET /api/admin/export/admissions.csv` | Admission datapoints of every stay, active and archived, for a later retraining spike (D8) | 3.2 |
| `GET, POST /api/patients/{id}/documents`, `GET /api/documents/{id}` | List, upload (multipart), download | 4.2 |

CORS (`main.py`) keeps `GET, POST, PUT, PATCH`; uploads add no header beyond
`Content-Type`.

## Real-time events (D3)

`GET /api/evenements` streams `text/event-stream`. Events: `alerte.creee`,
`alerte.resolue`, `service.modifie` (admission, discharge, admission edit, note),
`plan.modifie`; data `{"type": ..., "bedId": ..., "alertId": ...}` where relevant. A comment
line every 15 s keeps proxies from closing the stream. The browser re-reads
`GET /api/service` on every event and on every reconnection; on `alerte.creee` it also beeps
(D10) and, if that patient's drawer is open, switches it to the Alerts tab.

`backend/service/evenements.py` holds the broadcaster: a set of `asyncio.Queue`, the event
loop captured in the app lifespan, and `publier(event)` callable from synchronous handlers
through `loop.call_soon_threadsafe`.
