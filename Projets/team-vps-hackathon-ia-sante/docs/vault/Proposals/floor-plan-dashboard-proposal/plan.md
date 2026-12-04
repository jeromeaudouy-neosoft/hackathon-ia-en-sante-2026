---
type: proposal-plan
date: 2026-12-04
tags: [proposal, plan]
ai-first: true
proposal: "[[Proposals/floor-plan-dashboard-proposal/description|floor-plan-dashboard-proposal]]"
---
# Implementation plan

## For future agent

Step-by-step plan of the floor-plan-dashboard proposal, written on 2026-12-04 and revised
the same day against the developer's Stitch design (`resources/stitch-abstract-floorplan.md`,
`audits/2026-12-04-stitch-design-review.md`). A shared foundation (steps F1-F5) comes first;
then three tracks run in parallel (D4): **Track A**, the floor-plan canvas (the
developer); **Track B**, the rest of the interface (a second developer); **Track C**, the
sensor-triggered alert pipeline and its real-time notifications (a third developer). Each
track builds the API routes its own features need. Integration steps
close Phase 1; Phase 2 follows as ordered steps. Phase 3 is out of this plan (D12). Nothing
here may start before the proposal is Approved. Decisions `Dn` are in `decisions.md`, the
contract and screen layout in `specs/architecture.md`, the agent rules in
`specs/agents-baseline.md`. Visual details (colours, sizes, copy) follow the Stitch screen
unless a user story says otherwise (D18).

## Shape

```
F1 → F2 → F3 → F4 → F5   (foundation, sequential, merged to main before the tracks start)
                    │
     ┌──────────────┼────────────────────┐
 Track A (canvas)   Track B (interface)    Track C (alerts)
 A1 plan, cards     B1 UI primitives       C1 event stream
 A2 pan, zoom, HUD  B2 shell HUD           C2 alert pipeline, sensor, simulator
 A3 alert visuals   B3 admission + risk    C3 acknowledgement, history
 A4 editor + API    B4 drawer, discharge   C4 alert sound
 A5 touch, polish   B5 alert screens       C5 sensor stand-in, docs
                    B6 search
                    B7 documents
     └──────────────┼────────────────────┘
             I1 end-to-end demo, docs
             I2 remove /suivi
                    │
             Phase 2: P1 ... P6
```

Sync points between the tracks, the only moments one waits for the other:

| When | What | Why |
|---|---|---|
| A2 and B4 | Drawer opening shrinks the canvas container to the left 20 %; `centerOnBed` targets the narrowed view; `idleResetPaused` set while open | US 4.1, 2.3, 2.4 |
| A4 and B2 | The shell wires the canvas's `onPlanSave` to Track A's `PUT /api/etages/{id}/plan`; 409 handling | US 1.2 |
| B4 and C3 | The discharge route calls `resoudre_alertes_patient` | US 3.3 |
| A3, B5 and C1-C4 | A sensor event raises an alert (C), the snapshot reloads and the Alerts tab and beep react (B, C), the bed pulses (A) | US 5.1-5.3 |

Until a sync point, each track uses a stand-in: Track B the stub canvas (F3); Track A the
sandbox fixtures (F3); Tracks A and B the alerts table and snapshot of F4 (an alert row
inserted by a test or by hand shows up everywhere); every track the `publier` stub of F4.
Track C needs no interface to start: its steps are checked with pytest, `curl` and the
sensor stand-in. C1 to C3 come first in Track C because the other tracks' alert work waits
on them.

Each step is one branch and one pull request (`specs/agents-baseline.md`), and ends with
`bash scripts/check.sh` passing.

---

## Foundation

### F1. Agents baseline and quality gate (D15)

- [ ] Root `AGENTS.md`: "Rules of engagement" section and stack pointers; `frontend/AGENTS.md`
  quality bar after the Next.js blocks; new `backend/AGENTS.md`;
  `frontend/.claude/CLAUDE.md` and `backend/.claude/CLAUDE.md` importing `@../AGENTS.md`.
  Text from `specs/agents-baseline.md`.
- [ ] Backend: add `ruff` to `backend/requirements.txt` with a ruff config
  (`backend/pyproject.toml` or `ruff.toml`: line length 120, rules `E,F,I,UP,B`); run
  `ruff format` and `ruff check --fix` once on the existing code and commit that alone
  ("style: ruff baseline"), so later diffs stay clean.
- [ ] Frontend: add `prettier` (with `prettier-plugin-tailwindcss`, which orders classes),
  `vitest`; scripts `format`, `format:check`, `typecheck`, `test`; `.prettierignore` with
  `src/app/suivi/`.
- [ ] `scripts/check.sh`; `.github/workflows/ci.yml` running it (Python 3 + Node 24, as
  the Dockerfiles).
- [ ] `.devcontainer/project_setup.sh` installs nothing new by hand (ruff comes from
  `requirements.txt`, the rest from `npm ci`); verify.

Done when: `bash scripts/check.sh` passes locally and in CI on a branch with these changes
only.

### F2. Frontend restructure, Tailwind and design tokens (D5, D14)

- [ ] `git mv frontend/src/app/page.tsx frontend/src/app/suivi/page.tsx` (CRLF kept).
- [ ] Move `ANTECEDENTS`, `TRAITEMENTS`, `MOTIFS`, `SIGNAUX`, `LIEUX_DE_VIE`,
  `NIVEAUX_ACTIVITE`, `PRESENCES_AIDANT`, `MOBILITES` to `frontend/src/lib/choix.ts`
  (exported, same literal format); `/suivi` imports them. Point
  `backend/tests/test_risque_chute.py:test_listes_identiques_frontend_backend` at
  `choix.ts` (its regex `const X = \[(.*?)\n\];` still matches `export const`).
- [ ] Move the `request` helper and `API_URL` to `frontend/src/lib/api.ts`.
- [ ] Install Tailwind v4 as the bundled Next.js guide says
  (`node_modules/next/dist/docs/app/getting-started/css.md`: `tailwindcss`,
  `@tailwindcss/turbopack`, `turbopack.rules` in `next.config.ts`); check that `/suivi`'s
  global CSS still renders the same (Tailwind's base reset applies only where the new
  stylesheet is imported: import it from the new pages' layout, not the root one, if it
  disturbs `/suivi`).
- [ ] `src/styles/tokens.css`: the design's tokens as a `@theme` (list in the architecture
  spec, values in `resources/stitch-abstract-floorplan.md`), including the
  `alert-pulse` keyframes and a `prefers-reduced-motion` variant.
- [ ] Fonts Archivo, Commissioner, Source Code Pro through `next/font/google`, bound to
  the `font-headline`, `font-body`, `font-mono` tokens; Material Symbols as SVG icon
  components (pick the package, record it in `decisions.md`).
- [ ] Add `react-aria-components`.
- [ ] New `frontend/src/app/page.tsx`: empty full-bleed page on the `background` token with
  a link to `/suivi`.

Done when: `/suivi` behaves and looks exactly as the old home page; a test element on the
new page shows the design's teal, Archivo and a Material Symbol; backend tests pass against
`choix.ts`.

### F3. Shared contract, stub canvas, sandboxes (D4, D17)

- [ ] `src/lib/plan/types.ts` exactly as the "Canvas contract" of the architecture spec
  (zones, doors, protocol included).
- [ ] `src/lib/plan/plan-defaut.json` (default plan tables of the architecture spec).
- [ ] `src/lib/plan/geometry.ts`: `bedLabel(number, index)`, `bedRects(room)` (equal
  full-height slices under the room header), `fitTransform(plan, width, height, padding)`;
  Vitest tests.
- [ ] First primitives: `ui/Button` (primary, secondary, destructive, with icon),
  `ui/IconButton`, `ui/Badge` (error, warning, success, with icon), `ui/Pill`,
  `ui/HudSurface` (the frosted-glass container), styled as the design system's components;
  catalogue page `src/app/dev/ui/page.tsx`.
- [ ] `src/components/plan/FloorPlanCanvas.tsx`: the stub (static positioned elements
  honouring every prop: zones, rooms with header, equal bed sections with dashed dividers,
  the three card states in their design colours; `centerOnBed`, `resetView` no-ops; edit
  mode shows the edit toolbar only).
- [ ] Sandbox `src/app/dev/plan/page.tsx`: canvas with `plan-defaut.json` and fixture bed
  views; toggles for occupancy, risk level, protocol, alert, drawer open (container 100 % /
  20 %), edit mode; logs callbacks. Both `/dev/*` pages call `notFound()` when
  `process.env.NODE_ENV === "production"`.

Done when: `/dev/plan` renders the six rooms, four zones and twelve beds in the design's
colours; toggles change the cards; clicks are logged.

### F4. Backend foundation (D6, D7, D16)

- [ ] Package `backend/service/` (`__init__.py`, `modeles.py` for the new tables,
  `schemas.py`, `plan.py`, `router.py`), included from `main.py`. Move `Base`, `engine`,
  `SessionLocal`, `get_session` to `backend/db.py` so packages import them without
  importing `main`.
- [ ] Tables `floors`, `bed_assignments` and `alerts` (shape of the architecture spec;
  `patient_documents` arrives with B7). `alerts` is laid here so every track renders
  alerts before Track C's pipeline exists.
- [ ] `backend/service/evenements.py`: `publier(event: dict) -> None` as a no-op stub with
  its final signature (D4); Track C fills it in C1. Every mutating route of every track
  calls it.
- [ ] Seed: one floor ("Étage 2", sector "Ortho & gériatrie", `hospitalisation`) with the
  default plan read from `backend/service/plan_defaut.json`; the six active demo patients
  assigned to one bed per room (201-A, 202-A, 203-B, 204-A, 205-B, 206-C), each with
  `riskLevel` derived from its stored `risk` and `protocoleMobilite` derived from that
  level (D16). `reset_demo` clears the new tables first.
- [ ] `GET /api/service` (snapshot schema of the architecture spec, active alerts
  included).
- [ ] Tests: snapshot shape after reset (12 beds, 6 assigned); default plan in
  `backend/service/plan_defaut.json` equals `frontend/src/lib/plan/plan-defaut.json`
  (same pattern as the choice-list test).

Done when: `GET /api/service` returns the seeded floor and placements; existing tests still
pass (6 active patients after reset).

### F5. Walking skeleton

- [ ] `src/lib/useServiceState.ts`: loads the snapshot, exposes `{floor, patients, alerts,
  reload, error}` (event reload added in B5, on Track C's `useEvenements`).
- [ ] `src/lib/plan/bedViews.ts`: `buildBedViews(plan, patients, alerts)`; Vitest tests
  (empty bed, occupied with each risk level, alert code formatting `ALERT-07`).
- [ ] Home page renders the stub canvas full-bleed from the real snapshot; bed click logs
  for now.

Done when: the home page shows the default plan with the six demo patients' cards and
badges from the database. **All three tracks start here.**

---

## Track A: canvas (owner: developer; paths `src/components/plan/**`, `src/lib/plan/geometry.ts`, `src/app/dev/plan/**`, `backend/service/plan.py`)

### A1. Plan and bed cards (US 2.1, 2.2)

- [ ] Floor outline, zones (corridor dashed, nurses' station, restroom, supply), rooms
  with header (`ROOM 201`, Archivo bold uppercase) and door arc on `room.door`.
- [ ] Bed cards per the "Bed card anatomy" of the architecture spec: empty, occupied
  (name, "Risque élevé · 82 %", 44 px risk badge for `modéré` and `élevé`), selected ring;
  full-height sections with 2 px dashed dividers.
- [ ] Bed cards are buttons with an accessible name ("Lit 201-A, occupé, risque élevé");
  colour is never the only signal (badge icon, text).
- [ ] Label sizes: the design's sizes to start with; adjusted during testing on the screen
  the nurses' station will use (US 2.2 distance readability, audit S11).

Done when: in `/dev/plan`, every toggle combination matches the Stitch screen's cards.

### A2. Pan, zoom, focus, idle reset, zoom HUD (US 2.3, supports 2.4 and 4.1)

- [ ] `d3-zoom` on the stage (D2): drag and touch pan, wheel and pinch zoom, scale 0.25-2;
  `will-change: transform` only during gestures.
- [ ] `resetView` (fit whole floor), `centerOnBed` (animated, scale 0.32-0.65 in the
  narrowed container, applied after pending `ResizeObserver` updates), refit on container
  resize.
- [ ] Bottom-right zoom HUD (design): zoom out, percentage, zoom in, "Recentrer", idle
  countdown; idle reset after `idleResetMs` (15 s) without input, paused while
  `idleResetPaused` or in edition mode.
- [ ] Tests: `fitTransform` and the bed-centring maths in Vitest.

Done when: in `/dev/plan`, the drawer toggle refits to 20 %; centring on 206-C works at
both widths; the countdown appears and the view resets.

### A3. Alert visuals (US 5.2 visual part)

- [ ] Alert card: whole section pulsing `alert-pulse` (1.1 s, `error` to
  `on-error-container`, red glow), bell badge in the risk badge's place and size, centred
  `ALERT-XX` pill (`ui/Pill`, Source Code Pro), occupant name.
- [ ] `prefers-reduced-motion`: slower colour pulse without the glow, still red.

Done when: toggling an alert in `/dev/plan` shows and clears all three signals. Live alerts
come at the A3, B5 and C1-C4 sync point.

### A4. Visual editor (US 1.2)

- [ ] Edition mode: 20-unit grid on the floor, rooms ringed, edit toolbar top centre
  ("Mode édition du plan", "Ajouter une chambre", "Enregistrer", "Annuler"), as in the
  design.
- [ ] Floor resize from its right edge, bottom edge and bottom-right corner (origin fixed);
  rooms and zones dragged to move and resized from their bottom-right corner (minimum
  180 x 160 for rooms), everything snapped to `gridSize`; d3-zoom filtered so edit drags
  do not pan.
- [ ] Per room, in its header: "+ Lit" adds a bed section, "- Lit" removes the last one
  (refused with a message when its `BedView` has an occupant, D6), room number editable,
  delete an empty room; door side cycles on click. Beds are never dragged or rotated: a
  room is divided into one equal full-height section per bed (Q4).
- [ ] `validatePlan` in `geometry.ts` (inside the floor, no overlap between rooms or zones,
  touching edges allowed, unique numbers, >= 1 bed) with Vitest tests; "Enregistrer"
  disabled with the reason while invalid.
- [ ] Draft kept inside the canvas; `onPlanSave(draft)`, `onEditCancel()`.
- [ ] Backend `PUT /api/etages/{id}/plan` in `backend/service/plan.py`: validation
  mirroring `validatePlan`, stale `version` and occupied-bed removal → 409, publishes
  `plan.modifie`; pytest for each outcome.

Done when: in `/dev/plan`, a new room with three beds can be added, moved, resized and
saved (callback logged), the floor can be enlarged, and an occupied bed cannot be removed;
the route's tests pass. Sync point with B2 for the real save.

### A5. Touch and polish

- [ ] Tablet pass: pinch, pan and tap distinguished (a tap moves less than 12 px, as the
  design's prototype does); hit areas >= 44 px at default fit.
- [ ] Performance check with 30 rooms (sandbox fixture): no visible lag on pan.

---

## Track B: interface (owner: second developer; the paths not owned by Tracks A and C)

### B1. UI primitives (D14)

- [ ] `Drawer` (right, 80 % width, header slot, focus handling, `surface-enter` motion),
  `Dialog` (centred modal), `Tabs` (with icon and count pill), `Field` (label and hint),
  `TextField`, `NumberField`, `Select`, `MultiSelect` (checkbox group), `TagInput` (for
  Phase 2 medications), `SearchCombobox`, `Card` (outlined, action), `Toast`, each wrapping
  `react-aria-components` where a widget exists, each styled after the design system and
  shown in `/dev/ui`.

### B2. Shell HUD and plan saving (US 1.1, 2.2 floor selector; backend of 1.2)

- [ ] HUD areas of the architecture spec's "Screen layout": top-left header (brand, floor
  badge, ward summary computed from the snapshot), top-right search slot (filled in B6),
  pencil toggling the canvas mode (teal while active), gear opening the admin dialog
  (built in B5), bottom-left legend and sound toggle (D10; wired to Track C's `useAlertSound` in B5), bottom-right floor selector
  (current floor only enabled).
- [ ] Shell wires `onPlanSave` to Track A's `PUT /api/etages/{id}/plan` (A4), reloads the
  snapshot on success or 409, toasts the outcome.

### B3. Admission dialog and risk (US 3.1, 3.2)

- [ ] Backend: admission schema (fields of the architecture spec; current medications as tags
  from `TRAITEMENTS`, D8),
  `POST /api/lits/{bed_id}/admission/evaluation` (risk, level, default protocol, nothing
  saved) and `POST /api/lits/{bed_id}/admission`: builds `ProfilPatient` (way of life as
  `"lieu; activité"`, no observed signals), computes `risk`, `riskLevel` and
  `protocoleMobilite` (model inputs unchanged, D8; D16), creates patient, episode and assignment; 409 if the
  bed is occupied or an active patient already has the same identifier. Tests: success,
  occupied bed, duplicate identifier, invalid choice value, risk level thresholds, protocol
  default.
- [ ] Backend: `GET /api/admin/export/admissions.csv` (D8): one row per stay, active and
  archived, training-CSV columns then the new datapoints; test that a fresh admission's
  Sex and falls count appear in its row.
- [ ] Frontend: clicking an empty bed opens the admission `Dialog` ("Admettre un patient",
  "Lit 201-B · ROOM 201"), care setting, sector and bed read-only; groups "Démographie et
  séjour", "Profil clinique et risque de chute", "Cadre de vie et accompagnement" with the
  closed lists of `choix.ts` (D18); "Évaluer le risque" shows the result card (percentage,
  level, default protocol) before "Admettre et attribuer le lit".

### B4. Patient drawer, profile, notes, discharge (US 4.1, 4.2 profile, 3.3)

- [ ] Clicking an occupied bed opens the 80 % `Drawer` on the Profile tab (Alerts tab if the
  bed is in alert, US 5.3); the plan keeps the left 20 % and `idleResetPaused` is set (sync
  point with A2). Header: initials, name, bed chip, risk badge, subline (age, reason,
  protocol), close button. Tabs: Profil, Documents, Alertes (count pill when active).
- [ ] Profile tab: risk metric card on top (percentage, "Score 82/100", protocol, level
  pill); the admission groups editable except care setting, sector and bed (read-only,
  `notes.md`); mobility protocol select (D16); risk level read-only; "Enregistrer le
  profil" calls `PUT /api/patients/{id}/admission`, which recomputes risk; the bed card
  updates from the reloaded snapshot.
- [ ] Clinical notes card: text area, "Ajouter la note" (`POST /api/patients/{id}/notes`),
  timestamped list.
- [ ] "Sortie du patient" with a confirmation `Dialog`: `POST /api/patients/{id}/sortie`
  archives, frees the bed, resolves active alerts through Track C's
  `resoudre_alertes_patient` (C3; until it lands, the route leaves alerts as they are).
- [ ] Backend tests for the admission update, notes and discharge routes (including a
  protocol set by hand surviving a recompute).

### B5. Alert screens and live updates (US 5.3, 5.4 screens, 1.1 admin)

Built on Track C's routes and hooks (C1-C4); the screens can be laid out earlier against
alerts in the F4 snapshot.

- [ ] `useServiceState` reloads the snapshot on every event and reconnection of Track C's
  `useEvenements`; on `alerte.creee`, an open drawer of that patient switches to the Alerts
  tab.
- [ ] Alerts tab: active alert card (title, "ROOM 204 · LIT B · il y a 1 min", reason,
  "Acquitter l'alerte" as a destructive button), green "Aucune alerte active" card
  otherwise, and the alert history below (US 4.2; absent from the design, audit S26).
- [ ] Admin `Dialog` (gear): "Ouvrir le mode édition du plan" (same as the pencil) and
  "Simuler une alerte capteur" (select of monitored occupied beds, "Déclencher"). Bottom-left
  HUD "Simuler une alerte" button calling the simulator without `bedId`; sound toggle
  bound to Track C's `useAlertSound()`.

Done when: a simulator click makes a second browser window's bed pulse with the next
`ALERT-XX` code and beep within a second, and acknowledging it clears both windows (the
A3, B5 and C1-C4 sync point).

### B6. Search (US 2.4)

- [ ] `SearchCombobox` top right ("Rechercher un patient, une chambre, un lit"), hidden
  while a drawer is open, matching patient name, patient ID, room number and bed label;
  choosing a patient opens the drawer and calls `centerOnBed`; choosing a room or empty bed
  only centres the plan.

### B7. Documents tab (US 4.2)

- [ ] Backend: `patient_documents` table, upload (multipart, type and size checks), list,
  download; tests including a rejected type and an oversize file.
- [ ] Documents tab: "Ajouter un document" upload and a list of name and date; opening a
  document downloads or previews it.

---

## Track C: alerts (owner: third developer; paths `backend/service/alertes.py`, `capteurs.py`, `evenements.py`, `src/lib/useEvenements.ts`, `src/lib/alertSound.ts`, `scripts/capteur_simule.py`)

### C1. Event stream (D3)

- [ ] `service/evenements.py`: fill the F4 stub with the broadcaster (a set of
  `asyncio.Queue`, the loop captured in the app lifespan, `publier` callable from
  synchronous handlers through `loop.call_soon_threadsafe`), and `GET /api/evenements`
  (`text/event-stream`, a comment line every 15 s). `POST /api/demo/reset` publishes
  `service.modifie`.
- [ ] `src/lib/useEvenements.ts`: one `EventSource`, automatic reconnection, per-type
  callbacks and `onReconnect`.
- [ ] Tests: the broadcaster delivers one event to two subscribers and drops a closed one
  (tested on the broadcaster directly, not through the endless HTTP stream).

Done when: `curl -N` on the stream prints `service.modifie` after a demo reset.

### C2. Alert pipeline, sensor and simulator endpoints (US 5.1, 5.4)

- [ ] `service/alertes.py:declencher_alerte(bed_id, source)` with the rules of D9 (empty
  bed, protocol `autonome`, bed already in alert, otherwise next `seq`, stored, published
  as `alerte.creee`).
- [ ] `service/capteurs.py`: `POST /api/capteurs/sortie-lit` (`{bedId}`, optional
  `X-API-Key` through `risque_chute/router.py:verifier_cle`) and
  `POST /api/admin/simulation/sortie-lit` (`bedId` optional: first monitored occupied bed
  without an active alert).
- [ ] Tests: each pipeline rule; codes `ALERT-01`, `ALERT-02` in order; unknown bed;
  simulator without `bedId`, and with no eligible bed; key refused when one is configured.

### C3. Acknowledgement and history (US 5.3, 4.2 backend)

- [ ] `POST /api/alertes/{id}/resolution` (`acquittee`, publishes `alerte.resolue`; 409 if
  already resolved), `GET /api/patients/{id}/alertes` (active and past, newest first).
- [ ] `resoudre_alertes_patient(session, patient_id, resolution)` for Track B's discharge
  route (B4).
- [ ] Tests for both routes and the function.

### C4. Alert sound (US 5.2 sound, D10)

- [ ] `src/lib/alertSound.ts`: audio context created on the first click or key press, two
  short tones, mute state in `localStorage`; `useAlertSound()` returns `{muted, setMuted}`
  and beeps on `alerte.creee` from `useEvenements`.

### C5. Sensor stand-in and integration notes (US 5.1)

- [ ] `scripts/capteur_simule.py`: posts bed-exit events as the under-bed sensor would
  (bed id argument, key from an environment variable, optional repeat interval), for demos
  and for testing without the browser.
- [ ] `README.md` (French): the sensor contract: URL, body, `X-API-Key` header, the
  answers of D9, and how to point a real sensor at it.

Done when: `scripts/capteur_simule.py 204-A` makes a `curl -N` on the stream print
`alerte.creee` within a second, a second run answers `alerte-deja-active`, and
acknowledging through the API prints `alerte.resolue`.

---

## Integration

### I1. End-to-end demo and docs

- [ ] Demo script in `notes.md`: reset, admit a high-risk patient in 204-A (evaluate, then
  admit), badge appears, simulate an alert from the HUD, pulse and beep, acknowledge,
  discharge, bed greys out; edit the plan (add room 207 with two beds), admit into 207-B.
- [ ] Side-by-side check against the Stitch screen (layout, colours, card states, drawer,
  dialogs); differences either fixed or listed in `notes.md`.
- [ ] Run it on the Docker stack (`docker compose up -d --build`) and on Coolify; check SSE
  through the proxy (D3).
- [ ] `README.md` and `CONTEXTE.md` updated (French): new home page, routes, sensor
  endpoint and its key, quality gate.

### I2. Remove `/suivi` (D5)

- [ ] Delete `frontend/src/app/suivi/`, `styles.css` and the frontend helpers only it
  uses, and the home page's link to it; drop `src/app/suivi/` from `.prettierignore`.
- [ ] Backend routes used only by `/suivi` stay (D5).

Phase 1 is then complete: move the proposal to Pending Review.

---

## Phase 2 (after the Phase 1 review)

Ordered so the independent UI work comes first. Technical direction in D13; a revision of
this proposal confirms it before P3 starts. Each step adds its element as the Stitch screen
shows it (D18).

1. **P1. Patient list drawer** (US 7.1, 7.2): list icon in the top-right HUD; drawer with the
   "Alertes prioritaires" table above the admitted-patients `DataTable` (filters by name or
   ID, room, bed, risk tier including "À risque"; sort by risk, name, room or bed, stay
   length; direction toggle); row click opens the patient (Alerts tab when in alert) and
   centres the bed. Frontend only; the snapshot already carries the data.
2. **P2. Medications** (US 8.1): `TagInput` with free entries and quick-add presets in
   admission and profile; model scoring through the existing keyword encoding; optional
   encoding extension and retraining as a separate step.
3. **P3. Mistral settings and RAG** (US 6.1): `settings` table, masked key field and
   protocol documents in the admin dialog, passage splitting, `mistral-embed` embeddings,
   similarity search.
4. **P4. Prevention suggestions** (US 6.2): generated by the admission dialog's evaluation
   step and shown in the profile, with their protocol sources.
5. **P5. AI alert resolution** (US 6.4): the "Résolution recommandée" card in the Alerts tab.
6. **P6. Patient chat** (US 6.3): chat tab with quick actions and attachments, structured
   extraction into a proposed-changes summary, one-click apply, risk recomputed.

---

## Follow-ups outside this plan

- **Retraining spike** (D8): use the exported admission datapoints to retrain the model
  with Sex and Falls in 12 months on a target not derived from the fall history; the
  encoding changes in its three places and `scikit-learn` stays pinned.
- **Phase 3** (D12): one proposal per epic.

## Testing strategy

- **Backend (pytest, SQLite):** every new route's success and error statuses; pipeline
  rules (D9) and protocol defaults (D16) as plain-function tests; broadcaster fan-out; the
  default plan and choice lists identical across frontend and backend.
- **Frontend (Vitest):** pure functions only (`geometry.ts`, `bedViews.ts`, validation,
  formatting).
- **Manual:** `/dev/plan` and `/dev/ui` for visuals and interaction (pulse, drag, pinch)
  against the Stitch screen; the I1 demo script on the Docker stack before the demo.
- **Gate:** `scripts/check.sh` locally and in CI on every pull request.

## Migration and rollback

- **Database:** only new tables, created by `create_all` at startup; existing tables are
  untouched. Existing deployed databases get the floor seed when `floors` is empty; demo
  patients get beds through `POST /api/demo/reset`, run once after the first deployment.
- **Frontend:** the old interface stays at `/suivi` until I2, so the demo is never without
  a working UI.
- **Rollback:** reverting the frontend restores the old home page; the new tables are
  ignored by the old code and can stay. No data migration to undo.
