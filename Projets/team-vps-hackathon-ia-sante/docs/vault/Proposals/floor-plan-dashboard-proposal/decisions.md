---
type: proposal-decisions
date: 2026-12-04
tags: [proposal, decisions]
ai-first: true
proposal: "[[Proposals/floor-plan-dashboard-proposal/description|floor-plan-dashboard-proposal]]"
---
# Decisions and research

## For future agent

Decisions and research of the floor-plan-dashboard proposal, written on 2026-12-04 by the
AI agent (the developer supplied only the user stories in `specs/requirements.md`). Each
decision is numbered `Dn` and cited as such in `specs/architecture.md` and `plan.md`.
Library facts were checked on 2026-12-04; versions move, so re-check them before
implementing.

## Context the decisions start from

- **Current app.** `frontend/src/app/page.tsx` is one client component (739 lines, CRLF
  line endings) holding the whole UI: a list dashboard sorted by risk, patient list,
  team meeting, archives, assessment forms. `backend/main.py` is one FastAPI file with two
  tables, `patients` (stays stored as a JSON list of episodes) and `patient_profiles`, plus
  `facilities`. There are no migrations: `Base.metadata.create_all` creates new tables on
  an existing database but never alters an existing one (`CONTEXTE.md`).
- **Fall-risk model.** `backend/risque_chute/` wraps a logistic regression trained on 30
  fictional patients (`train_model/Hackathon_Chutes_30_patients.csv`). Its inputs are the
  `ProfilPatient` fields in `backend/risque_chute/schemas.py`: weight, medical history,
  way of life (`"lieu; activité"`), current medications, caregiver presence, days in
  hospital, reason for admission, mobility, observed signals; age comes from the patient.
  Its target, "the patient has already fallen", is derived from the CSV column
  `Historique médical`. `risque_chute/encodage.py:niveau` maps the probability to
  `faible` (< 0.3), `modéré` (< 0.6) and `élevé`.
- **Installed versions** (2026-12-04): Next.js 16.5.0, React 19.3.1, FastAPI 0.165.1,
  Starlette 1.10.0, SQLAlchemy 2.1.9. The backend runs as one uvicorn process
  (`backend/Dockerfile`, no `--workers`).
- **Team split.** Three developers work in parallel from a shared foundation: the
  developer on the floor-plan canvas, a second developer on the rest of the interface, a
  third on the sensor-triggered alert pipeline and its real-time notifications. Each
  builds the API routes its own features need (D4).

## D1. Render the floor plan as positioned HTML elements drawn by React, not on an HTML canvas

> Amended 2026-12-04 (source: `audits/2026-12-04-stitch-design-review.md`, finding S1).
> Previously: the plan was an `<svg>` element. The design's bed sections are HTML cards with
> truncated multi-line text, icons and the design system's badges, which SVG cannot wrap
> or truncate and can only host through `foreignObject`.

The "canvas" of the user stories (the 2D floor-plan surface) is a stage `<div>` moved and
scaled by a CSS `transform`; rooms, zones and bed sections are absolutely positioned React
elements inside it, in plan units (1 unit = 1 CSS pixel at scale 1), as in the developer's
Stitch prototype (`resources/stitch-abstract-floorplan.md`). Bed sections are `<button>`
elements that reuse the UI primitives of D14 (`Badge`, `Pill`). SVG is used only for
decorations (door arcs). Everything said below in favour of SVG (DOM nodes, CSS animation,
accessibility, hand-written editor) holds for HTML elements too; HTML adds text wrapping
and truncation and direct reuse of the shared components.

Options weighed (the first row was the original choice):

| Option | For | Against |
|---|---|---|
| SVG + React (chosen until S1) | Each bed section is a DOM node: CSS handles the red blinking (US 5.2) and colours; text stays crisp at any zoom (US 2.2 distance-readable labels); clicks, focus and screen readers work per element; a few dozen rooms is far below SVG's performance limits | Editor handles (drag, resize, snap) are hand-written |
| react-konva (Konva on `<canvas>`) | Built-in `Transformer` for drag/resize handles | Blinking, text and accessibility are redrawn by hand; react-konva 19.3 requires React >= 19.3.0 exactly in step with Konva releases, an extra coupling for a hackathon |
| PixiJS (WebGL/WebGPU, with `@pixi/react` v8 and a viewport plugin) | GPU rendering scales to thousands of objects; ticker-driven animation and filters (glow, pulse); `@pixi/react` v8 targets React 19 | The scene is a few dozen rectangles, far below where GPU rendering pays off; text is rasterised and must be re-rendered to stay crisp when zoomed (US 2.2 labels); bed sections are not DOM elements, so keyboard and screen-reader access rely on Pixi's accessibility overlay; the canvas cannot reuse the DOM primitives of D14, so the risk and alert badges would be drawn twice (US 5.2 asks them harmonised with the list views); WebGL needs a client-only import in Next.js and pixel-based visual tests; pan and zoom need a community plugin whose Pixi v8 support was not confirmed (2026-12-04) |
| tldraw / Excalidraw | Full editors | Far beyond the need (free-form whiteboard, not rooms and beds); tldraw's licence, as of its v3 terms (not re-checked), asks for a watermark or a paid licence in production |
| Fabric.js | Mature canvas editor | Imperative object model fighting React state; same drawbacks as Konva for blinking and text |

| **Positioned HTML + React** (chosen) | Everything SVG offers, plus text wrapping and truncation, and the same primitives as the rest of the interface; matches the prototype's markup | Text is rasterised during a CSS scale animation (`will-change` set only while a gesture runs, so it re-renders crisp at rest) |

The editor's needs (move and resize rectangles on a grid, add or remove bed sections) are
small enough that hand-written pointer handling stays short: `pointerdown` with
`setPointerCapture`, plan coordinates from the zoom transform's `invert`, rounding to the
grid.

## D2. Pan and zoom with d3-zoom

`d3-zoom` (with `d3-selection` and `d3-transition`) drives pan and zoom on the plan's stage (D1): mouse
drag and touch drag pan, wheel and pinch zoom (US 2.3), and programmatic transforms with
animated transitions, which give `centerOnBed` (US 2.4) and the idle reset (US 2.3)
directly. It is framework-agnostic, so it carries no React-version coupling. Known React
points: attach it in a `useEffect` (wheel listeners must be non-passive, which JSX
handlers cannot declare), keep the zoom state on the element, and in edit mode use
`zoom.filter` so a drag that starts on a room or a handle edits instead of panning.

Rejected: `react-zoom-pan-pinch` (wraps HTML with CSS transforms; its panning and the
editor's drags would need extra arbitration) and a hand-written gesture layer (pinch on
touch screens is the error-prone part d3-zoom already solves).

## D3. Real-time alerts over Server-Sent Events, actions over REST

Alerts flow one way, server to browser; every action (resolve an alert, admit, discharge)
is an ordinary REST call. Server-Sent Events (SSE: one long HTTP GET whose response is a
stream of text events, read in the browser by `EventSource`, which reconnects by itself)
fit that shape. FastAPI >= 0.135 has native SSE (`fastapi.sse.EventSourceResponse` with a
generator); the repository runs 0.165.1.

- **Event content.** Each event only names what changed (`alerte.creee`,
  `alerte.resolue`, `service.modifie`, `plan.modifie`); the browser then re-reads the
  ward snapshot (`GET /api/service`). The snapshot is small (one floor, a few dozen beds),
  and re-reading it after every event or reconnection means the browser can never drift
  from the database.
- **In-process broadcaster.** A single uvicorn process (see Context) lets an in-memory
  fan-out (one `asyncio.Queue` per connected browser) replace a message broker. The REST
  handlers are synchronous (`def`) and run in a worker thread, so they publish through
  `loop.call_soon_threadsafe`, with the loop captured at startup. Running several workers
  would need Postgres `LISTEN/NOTIFY` instead; out of scope.
- **Proxies.** Coolify's reverse proxy may buffer or time out idle streams: the stream
  sends `Cache-Control: no-cache` and `X-Accel-Buffering: no` and a comment line every
  15 s.

Rejected: WebSocket (two-way channel not needed; reconnection and resynchronisation by
hand) and polling (the alert latency of US 5.1 would depend on the poll interval).

## D4. One shared contract, three tracks, stubs from day one

> Amended 2026-12-04 (developer's request). Previously: two tracks, the canvas and "the
> rest of the interface and the backend"; the alert pipeline now has its own developer,
> and the API is no longer a single track's: each track writes the routes its features
> need.

Three tracks run in parallel after the foundation:

- **Track A, canvas** (the developer): the floor-plan component and the plan-saving route.
- **Track B, interface** (second developer): the shell, drawer, dialogs and forms, and the
  routes behind them (admission and risk, profile, notes, discharge, documents, export).
- **Track C, alerts** (third developer): the sensor-triggered pipeline (D9), sensor and
  simulator endpoints, acknowledgement and alert history routes, the event stream (D3),
  and the browser side of notifications (event subscription, beep, D10). The alert
  *screens* stay with the tracks that own the surfaces: the pulsing bed card with A, the
  Alerts tab, admin simulator dialog and sound toggle with B.

The parallel split works only if the tracks meet at small, fixed contracts, written before
any track starts:

- **Data types** in `frontend/src/lib/plan/types.ts`: the floor-plan geometry
  (`FloorPlan`, `Room`, `BedSection`) and the per-bed display state (`BedView`: empty or
  occupied, risk level, active alert code).
- **Component contract**: `FloorPlanCanvas` props and imperative handle
  (`specs/architecture.md`, section "Canvas contract").
- **A stub implementation** of `FloorPlanCanvas` that already honours the contract with a
  plain static rendering (no pan, zoom or editor). Track B builds the page around
  it from day one; the developer's track replaces its internals without changing its
  props.
- **A sandbox page** `/dev/plan` rendering the canvas with fixture data and toggles
  (occupancy, risk, alert, side panel open, edit mode), so the canvas track iterates with
  no backend and no shell.
- **Backend seams laid in the foundation**: the `alerts` table and the active alerts in the
  ward snapshot (`GET /api/service`), so A and B render alerts from fixtures before C's
  pipeline exists; and `backend/service/evenements.py:publier(event)`, a no-op stub with
  its final signature, which every track's mutating routes call from day one and Track C
  later fills with the broadcaster, as Track A fills the stub canvas.
- **The HTTP API** is specified route by route in `specs/architecture.md` before the tracks
  start; each route is built by the track that needs it, and a change to a route another
  track consumes needs that track's agreement.
- **Directory ownership** (tables in `specs/architecture.md`): Track A owns
  `frontend/src/components/plan/` and `backend/service/plan.py`; Track C owns the alert
  and event modules on both sides; Track B owns the rest. The shared contract, the UI
  primitives of `frontend/src/components/ui/` (D14), the table definitions and the API
  client change only additively or by agreement of all tracks. Each track's merge
  requests then rarely touch another's files.

## D5. Keep the current app at `/suivi` instead of rewriting or deleting it

The floor plan becomes the home page (US 2.2), and the developer expects the frontend to
change drastically: the new interface is built from scratch on the component layers of
D14, reusing nothing of the old page's markup or CSS. The current single-file app moves
unchanged to `frontend/src/app/suivi/page.tsx` (with `git mv`, keeping its CRLF line endings), so
assessments, the team meeting and archives stay available and nothing is lost during the
hackathon. The closed choice lists it shares with the backend move to
`frontend/src/lib/choix.ts`, which both pages import;
`backend/tests/test_risque_chute.py:test_listes_identiques_frontend_backend` reads that
file instead of `page.tsx`. `/suivi` is a transitional reference, not a base to build on;
it is removed at the end of Phase 1 (plan step I2; Q3 resolved on 2026-12-04). The backend
routes only it uses (`/api/patients/{id}/assessments`, `/actions`, `/restore`, `/profile`)
stay until a later proposal decides, since removing them touches the seed and the tests.

## D6. Store the floor plan as one JSON document per floor

Table `floors` holds one row per floor with the layout as JSON (`width`, `height`,
`gridSize`, rooms with position, size, number and an ordered list of bed sections), plus a
`version` integer for optimistic concurrency. The editor saves the whole document at once
(US 1.2 "Enregistrer"), which matches a JSON column; rooms and beds are never queried
individually. The server validates the document on save (inside the floor, no overlapping
rooms, unique room numbers, at least one bed per room) and refuses (HTTP 409) a save that
removes an occupied bed section or whose `version` is stale.

Bed sections have a stable `id` (seeded beds `bed-201-a`, new ones a UUID) and a **label
derived from position**: room number plus a letter by order (`201-A`, `201-B`). The editor
removes only the last bed section of a room, so a removal never relabels an occupied bed.

## D7. Assignments, alerts and documents in new tables; admission data in the episode JSON

- `bed_assignments(bed_id primary key, patient_id unique)`: one patient per bed and one bed
  per patient, enforced by the database.
- `alerts`: sequential number (`seq`, shown as `ALERT-01`, `ALERT-02`, ...), bed, patient,
  source (`capteur` or `simulation`), status (`active`, `resolue`), timestamps, resolution
  reason (`acquittee` or `sortie`). One active alert per bed at most: a repeated sensor
  event for a bed already in alert is ignored.
- `patient_documents`: file bytes in the database (fictional demo data, files <= 10 MB),
  so deployment needs no shared volume.
- The admission form's answers (US 3.1) go into the current episode's JSON under
  `admission`, like `profil` today: new tables are created by `create_all`, but new columns
  on `patients` would not reach an existing database.

## D8. Keep the trained model and its inputs; record the other admission fields

US 3.2 names Sex and "Falls in 12 months" as model inputs. The training CSV has no sex
column, and its fall history is exactly what the target is derived from: feeding "Falls in
12 months" to the model would give it the answer it is meant to estimate. Phase 1 keeps the
trained model unchanged and builds its `ProfilPatient` from the admission answers; Sex,
Falls in 12 months, medical history text and home environment are recorded and displayed,
not scored. The developer confirmed this reading on 2026-12-04 (Q1).

**The new datapoints are kept for a later retraining spike** (Q1). Sex, Falls in 12 months,
home environment and the other admission answers are stored as structured values (closed
lists and numbers in the episode's `admission` object, never folded into free text), and
`GET /api/admin/export/admissions.csv` exports one row per stay: the training CSV's columns
(`train_model/Hackathon_Chutes_30_patients.csv`) filled from the admission, then one column
per new datapoint (`Sexe`, `Chutes_12_mois`, `Environnement_domicile`, `Protocole_mobilite`)
and the computed risk. A spike can append these rows to the training set, define a target
that is not derived from the fall history, and retrain; that spike is outside this
proposal.

**Current medications are entered at admission in Phase 1** (Q2, resolved 2026-12-04),
although US 3.1 postpones them to US 8.1: the model scores five medication classes and the
medication count, and leaving them empty would lower every risk. Phase 1 offers them as
tags picked from the closed list `TRAITEMENTS` (`backend/risque_chute/choix.py`); US 8.1
(Phase 2, step P2) adds free entries and the design's quick-add presets.

The risk level is computed by the backend with `risque_chute/encodage.py:niveau` and stored
in the episode, so the canvas and the list views read one value; it is read-only in the
interface. Whether a patient is under bed-exit monitoring is the mobility protocol of D16,
defaulted from this level (US 3.2: moderate or high risk needs monitoring).

## D9. Bed-exit pipeline rules

`declencher_alerte(bed_id, source)` in a new `backend/service/alertes.py` is the single
entry point for the sensor endpoint (US 5.1) and the simulator (US 5.4):

1. Empty bed: ignored, answered `200 {"ignoree": "lit-vide"}`.
2. Occupant whose mobility protocol (D16) is `autonome`: ignored, `"sans-surveillance"`.
3. Bed already in alert: ignored, `"alerte-deja-active"`.
4. Otherwise: the next `seq` is taken, the alert stored, `alerte.creee` broadcast, `201`.

The sensor endpoint reuses the optional `X-API-Key` check of
`risque_chute/router.py:verifier_cle`. The simulator endpoint has no key, because the
browser cannot hold a secret (`NEXT_PUBLIC_*` values are public); the admin panel lists
only beds whose occupant is under monitoring, so a demo click always raises an alert. The
simulator's `bedId` is optional: without it the backend picks the first monitored occupied
bed without an active alert, which serves the design's one-click "simulate" button on the
dashboard (audit S18).

## D10. Sound on by default, unlocked by the first user gesture

> Amended 2026-12-04 (audit S17). Previously: sound off until the user enabled it.

Browsers block audio until the page receives a click or a key press. Sound is on by
default, as in the design; the page creates its audio context on the first click or key
press anywhere, which any use of the dashboard provides. The bottom-left toggle switches
between "Son activé" and "Muet" (remembered in `localStorage`). Alerts beep through the Web
Audio API (two short oscillator tones, no audio file). The beep and the mute state are
Track C's (`src/lib/alertSound.ts`), the toggle in the HUD Track B's, the visual alert (bell
badge, `ALERT-XX` pill, blinking) the canvas's (D4).

## D11. Frontend tests with Vitest for pure logic, plus CI for both sides

The frontend has no test runner. The contract's pure functions (bed labels, grid snapping,
plan validation, `buildBedViews`) carry the parallel split, so Vitest is added for them,
and a CI workflow runs `scripts/check.sh` (D15: backend lint, format check and tests;
frontend lint, format check, type check and tests) on every push. Interaction (drag, pinch, blink) is checked by hand in the sandbox.

## D12. Plan scope: Phase 1 in detail, Phase 2 as steps, Phase 3 left to later proposals

`plan.md` details Phase 1 (POC, epics 1-5), which is what the hackathon demo needs, and
gives Phase 2 (epics 6-8) as ordered steps with their main technical choices (D13).
Phase 3 (epics 9-10: accounts and roles, multi-floor, intercom, handover briefing, home
care map) changes authentication, hardware and the product's scope; each of those becomes
its own proposal, so its user stories stay in `specs/requirements.md` as backlog only.

## D13. Phase 2 technical direction (provisional)

- **LLM:** the official `mistralai` Python SDK, called from the backend only. The API key
  (US 6.1) is stored server-side in a `settings` table, never returned to the browser
  (the admin panel shows only its last four characters); a `MISTRAL_API_KEY` environment
  variable, when set, takes precedence.
- **RAG** (retrieval-augmented generation: the protocol passages most similar to the
  question are fetched and given to the LLM with it): documents are split into passages,
  embedded with `mistral-embed`, and stored in a Postgres table as JSON vectors; similarity
  is computed in NumPy. A few hundred passages need no vector database, and Coolify's
  Postgres needs no `pgvector` extension.
- **PDF text:** `pypdf` for text PDFs; scanned documents are out of scope until needed.
- **Medications (US 8.1):** free entries are allowed; `encodage.py` already recognises a
  medication by keyword (`contient`), so known classes still score, and unknown ones count
  only in the medication count. Adding keywords (for example metoprolol, fentanyl) means
  changing the encoding in all three places and retraining (`CONTEXTE.md`, rule 1).

These choices are revisited in a revision before Phase 2 starts if Phase 1 changes them.

## D14. Reusable frontend components: primitives, features, thin pages

The developer expects the frontend to change drastically and asked for reusable
components (2026-12-04). The current UI is one 739-line component with page-specific CSS
classes; the new one is built in three layers, each importing only from the layers below:

| Layer | Path | Rules |
|---|---|---|
| UI primitives | `src/components/ui/` | Domain-free (no patient, bed or alert notion), data in props only, no fetching, accessible, styled with Tailwind classes built on the design tokens. Examples: `Button`, `IconButton`, `Badge`, `Pill`, `SlideOver` (the 80 % side panel container), `Tabs`, `Dialog`, `Field`, `Select`, `MultiSelect`, `SearchCombobox`, `DataTable`, `Toast` |
| Feature components | `src/components/<feature>/` (`plan`, `patient`, `alertes`, `admission`, `admin`, `shell`) | Domain components composed of primitives; presentational by default (props in, callbacks out); data access only through hooks from `src/lib/` |
| Pages | `src/app/**/page.tsx` | Thin: call the data hooks, compose feature components, hold page state (which panel is open, which bed is selected) |

Supporting choices:

- **Accessible behaviour from React Aria Components** (`react-aria-components`, Adobe,
  unstyled; React 19 supported since its v1.3.0 and v1.8.0 releases). It covers
  this project's hard widgets: `ComboBox` for patient search (US 2.4), `Tabs` (US 4.2),
  `Dialog`/`Modal` (discharge confirmation, US 3.3), `Table` with sorting (US 7.1, 7.2),
  `Select`, `CheckboxGroup`. The primitives in `src/components/ui/` wrap it, so feature code
  never imports it directly and a later swap touches one folder. Rejected: Radix UI (no
  combobox or table), a styled kit such as MUI (its look fights the distance-readable
  design and adds weight), writing the widgets by hand (keyboard and screen-reader
  behaviour is where hand-written widgets fail).
- **Styling: Tailwind CSS v4 with the design's tokens.**
  > Amended 2026-12-04 (audit S2). Previously: CSS Modules, Tailwind rejected as a new
  > toolchain. The developer's Stitch design is written in Tailwind with a complete token
  > configuration, so its markup can be ported almost as is.

  The "WardWatch" tokens (colours, type scale, radii, spacing, motion) are declared once in
  `src/styles/tokens.css` as a Tailwind v4 `@theme`, with the design's names (`primary`,
  `surface-container-low`, `warning-container`, `text-title-lg`, `rounded-md`,
  `duration-state-change`), so classes read like the prototype's. Components use these
  classes, never raw colour values or arbitrary values. Primitives own their class lists
  and expose variants as props (`<Button variant="destructive">`), so reuse does not depend
  on copying classes. Next.js 16 installs Tailwind with `tailwindcss` and
  `@tailwindcss/turbopack` (`node_modules/next/dist/docs/app/getting-started/css.md`). The
  old global `styles.css` stays for `/suivi` only. Fonts (Archivo, Commissioner, Source Code
  Pro) load through `next/font/google`; icons are Material Symbols as SVG components, not
  the icon font.
- **A component catalogue page** `/dev/ui` (dev only, like `/dev/plan`) shows each
  primitive in its states. It replaces Storybook, which would add a second build for a
  two-person team.
- **Component conventions** (one component per file, exported `XxxProps` type, variants as
  props, client components only where interaction needs them) are part of the agents
  baseline (D15).
- **The design system's components map to primitives**: Badge (status pill with icon:
  error, warning, success), Button (primary, secondary, destructive, icon, with icon), Card
  (outlined, action, interactive), Input Field (text with hint, search), Tabs (with icon),
  plus the HUD surface (frosted glass) used by every floating control.

## D15. An agents baseline: rules of engagement and a minimum code quality

The developer asked for a baseline `AGENTS.md` defining the rules of engagement of AI
agents and a minimum code quality for frontend and backend (2026-12-04). The draft
contents are in `specs/agents-baseline.md`, reviewed with this proposal and created in the
first foundation step. Shape:

- **Root `AGENTS.md`** gains a "Rules of engagement" section (applies to every agent and
  every directory) and a pointer to the per-stack files.
- **`frontend/AGENTS.md`** gains the frontend quality bar below the Next.js block that
  `next dev` maintains; **`backend/AGENTS.md`** is new with the backend quality bar.
- **Loading.** Mistral Vibe and Codex read `AGENTS.md` files natively. For Claude Code,
  `frontend/.claude/CLAUDE.md` and `backend/.claude/CLAUDE.md` import their sibling
  `AGENTS.md` (`@../AGENTS.md`), the pattern `docs/vault/.claude/CLAUDE.md` already uses.
- **Enforcement by tools, not prose.** Every rule a tool can check is checked by
  `scripts/check.sh` (one command, run by agents before declaring work done and by CI):
  Ruff lint and format plus pytest for the backend; ESLint, Prettier check, `tsc --noEmit`
  and Vitest for the frontend. New dev dependencies: `ruff` (backend), `prettier`,
  `vitest` (frontend). The one-time reformatting of existing backend files happens in the
  foundation step, before the tracks branch, so it never conflicts with their work.
  The moved `/suivi` page is excluded from Prettier to keep its CRLF diff readable.

## D16. A staff-set mobility protocol decides who raises bed-exit alerts

Added 2026-12-04 (audit S23). The design separates the model's risk level from a "Mobility
Protocol" chosen by staff, and US 5.1 speaks of a patient whose *instruction* ("consigne")
is to get up only under supervision. Each stay stores `protocoleMobilite`:
`surveillance` (lever sous surveillance, bed-exit alarm on), `aide-a-deux` (two-person
assist, alarm on) or `autonome` (alarm off). At admission it defaults from the risk level
(`modéré` or `élevé` gives `surveillance`, `faible` gives `autonome`), which keeps US 3.2's
automatic flag; staff can change it in the profile tab. Recomputing the risk later does not
overwrite a protocol staff changed by hand (`protocoleManuel: true`). The alert pipeline
(D9) reads the protocol. The risk level itself is never edited by hand.

## D17. Decorative zones and doors in the floor plan

Added 2026-12-04 (audit S7). The design draws a corridor, a nurses' station, an accessible
restroom and a supply room, and a door on each room. `FloorPlan.zones` holds labelled
rectangles without beds (`kind`: `couloir`, `poste-de-soins`, `sanitaires`, `reserve`,
`autre`), moved and resized in the editor like rooms; `Room.door` names the wall carrying
the door (`top`, `bottom`, `left`, `right`). Both enter the contract in F3 so adding them
later does not change the shared types. The default plan takes its geometry from the
design (floor 1040 x 680) and its bed mix from US 2.1.

## D18. The design gives the look; the stories give the content

Added 2026-12-04 (audits S21, S27). Where the Stitch prototype and the user stories differ,
the stories decide what is collected and what happens; the design decides layout, visual
language and the details the stories leave open.

- **Choice lists**: forms use the closed lists of `frontend/src/lib/choix.ts` (shared with
  the model) and the values written in US 3.1, not the prototype's English mock lists; the
  prototype's field groups and order are kept.
- **Copy**: French, translated from the prototype's labels in its calm, verb-first voice;
  bed and room codes keep the stories' form (`ROOM 201`, `201-A`).
- **Later phases**: elements of later phases present in the prototype (home care map, AI
  briefing, patient list, LLM chat tab, intercom, LLM recommendations, Mistral key, RAG
  documents, multi-floor builder) are not rendered in Phase 1, not even disabled; each
  later step adds its element as the prototype shows it.

## D19. Icons: Material Symbols SVG files rendered through SVGR

Recorded on 2026-12-04 in plan step F2, which asked for the icon package to be picked and
recorded here. The design uses Material Symbols Outlined (`resources/stitch-abstract-floorplan.md`).

- **Chosen**: `@material-symbols/svg-400` (Apache-2.0, 13 MB unpacked: one SVG file per
  icon, weight 400), imported as React components through the `@svgr/webpack` loader in
  `frontend/next.config.ts` (`turbopack.rules`, the pattern of the Next.js guide). Every
  icon used is re-exported once from `frontend/src/components/ui/icons.ts`
  (`WarningIcon`, `NotificationsActiveIcon`...), sized `1em` and coloured `currentColor`,
  so feature code writes `<WarningIcon className="text-warning" />`. Adding an icon is
  one line in that file. The SVG is inlined in the page: no font to load and no flash on
  the alert badges.
- **Rejected**: `@material-symbols-svg/react` (ready-made React components) weighs 333 MB
  unpacked in 23,800 files, which every `npm ci` (CI, the frontend Dockerfile) would pay.
  The Material Symbols web font (`material-symbols`, `react-material-symbols`) loads the
  whole font and renders a ligature name until it arrives. A hand-copied set of SVG paths
  needs no dependency but makes each new icon a manual copy.
- **Tailwind scope**: `next.config.ts` applies the Tailwind loader only to
  `src/styles/*.css`, and the root layout imports no stylesheet: `/suivi` keeps its own CSS
  (`src/app/suivi/layout.tsx`) without Tailwind's reset (D5), and the new pages import
  `src/styles/globals.css`. The home page links to `/suivi` with a plain link, so the two
  stylesheets never share a page.

## Sources

- [FastAPI: Server-Sent Events tutorial](https://fastapi.tiangolo.com/tutorial/server-sent-events/)
  and [reference](https://fastapi.tiangolo.com/reference/sse/): native SSE since 0.135.0.
- [react-konva v19.3.0 release](https://newreleases.io/project/github/konvajs/react-konva/release/v19.3.0)
  and [release notes](https://raw.githubusercontent.com/konvajs/react-konva/master/RELEASE_NOTES.md):
  minimum React 19.3.0.
- [d3-zoom documentation](https://d3js.org/d3-zoom): pan, wheel and pinch, programmatic
  `zoom.transform` with transitions.
- [use-d3-pan-zoom](https://github.com/ts-web/use-d3-pan-zoom): non-passive wheel
  listeners in React.
- [PixiJS React v8 announcement](https://pixijs.com/blog/pixi-react-v8-live) and
  [`@pixi/react` 8.0.5 README](https://cdn.jsdelivr.net/npm/@pixi/react@8.0.5/README.md):
  React 19 required, `pixi.js` ^8.2.6.
- [React Aria Components](https://react-spectrum.adobe.com/react-aria/components.html),
  releases [v1.3.0](https://react-aria.adobe.com/releases/v1-3-0) and
  [v1.8.0](https://react-aria.adobe.com/releases/v1-8-0): React 19 support; Table sorting,
  ComboBox, Tabs.
