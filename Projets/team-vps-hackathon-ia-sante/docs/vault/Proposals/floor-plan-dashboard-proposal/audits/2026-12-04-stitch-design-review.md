---
type: proposal-audit
date: 2026-12-04
tags: [proposal, audit, design]
ai-first: true
proposal: "[[Proposals/floor-plan-dashboard-proposal/description|floor-plan-dashboard-proposal]]"
---
# Audit: proposal versus the Stitch design (2026-12-04)

## For future agent

Cross-check of the proposal documents (requirements, decisions, architecture, plan) against
the developer's Stitch design, the screen "WardWatch - Abstract Room Floorplan" and the
"WardWatch" design system, written by the AI agent on 2026-12-04 at the developer's
request. What the screen shows is recorded in `resources/stitch-abstract-floorplan.md`.
Each finding carries a status: `resolved` (the proposal was changed, the change is named),
`debunked` (not an issue) or `irrelevant` (outside this proposal's scope). A finding that
needs the developer's choice is resolved by registering it in `open-questions.md`, whose
gate then blocks approval.

Rule applied throughout: **the user stories win over the design** where they conflict
(they are the specs), and **the design wins over the agent's own choices** (layout, visual
language, tokens, details the stories leave open).

## Summary

The design and the proposal agree on the essentials: full-bleed floor plan with floating
controls, full-height bed sections with dashed dividers, risk badge and pulsing alert
with a centred `ALERT-XX` pill, 80 % patient drawer with Profile, Documents and Alerts tabs,
risk metric on top of the profile, simulator in the admin panel, pencil for edit mode,
snap-to-grid room editing with Save and Cancel, 20 % strip centring, idle reset.
28 findings: 24 resolved by changes, 1 resolved as a new open question (Q4), 3 irrelevant. The
largest changes: the plan is rendered as HTML instead of SVG (D1), styling moves to
Tailwind with the design's tokens (D14), a staff-set mobility protocol drives alerts (D16),
the floor plan gains decorative zones and doors (D17).

## Rendering and styling

### S1. Bed cards are rich HTML cards, which SVG renders poorly `resolved`

The design's bed sections are buttons holding several text lines with truncation
(`truncate` on the patient name), Material Symbols icons, and the design system's badges
and pills. SVG text neither wraps nor truncates, and placing HTML components inside SVG
needs `foreignObject`. D1 (SVG) would have meant redrawing every badge in SVG and losing the
shared components of D14. **Change:** D1 amended: rooms and beds are absolutely positioned
HTML elements in a CSS-transformed stage (as the prototype does), SVG only for decorations
(door arcs); d3-zoom (D2) and the editor's pointer handling are unchanged.

### S2. The design is written in Tailwind with a complete token configuration `resolved`

The screen and the design system components are Tailwind markup with a theme of colours,
type scale, radii, spacing and motion. D14 had rejected Tailwind for CSS Modules, which
would force a manual translation of every component. **Change:** D14 amended to Tailwind CSS
v4 with the design tokens ported to its CSS `@theme`; primitives keep encapsulating their
class lists, so the reusability rules hold. `specs/agents-baseline.md` updated accordingly.

### S3. The proposal's token names were invented `resolved`

Architecture listed `--lit-vide`, `--risque-eleve` and similar. **Change:** the tokens
section of `specs/architecture.md` now maps each plan state to the design's tokens
(`primary` occupied, `surface-container` empty, `warning-container` risk badge, `error`
pulse and `error-container` pill).

### S4. Fonts and icons `resolved`

Archivo, Commissioner and Source Code Pro (Google Fonts) and Material Symbols. **Change:**
F2 loads the fonts with `next/font/google` and the icons as SVG components (not the
icon font), package picked in F2.

### S5. Dark palette `irrelevant`

The design system defines a dark theme; the screen and the stories use light only. Out of
Phase 1.

## Floor plan

### S6. Default plan: geometry from the design, bed mix from the stories `resolved`

The design's floor is 1040 x 680 with two rows of three rooms around a corridor; its mock
beds (2, 1, 2, 1, 1, 1) do not meet US 2.1 (a mix of 1, 2 and 3 beds, labels such as
`203-C`). **Change:** the default plan table in `specs/architecture.md` adopts the design's
floor size and row layout and keeps the stories' bed mix (201: 1, 202: 2, 203: 3, 204: 1,
205: 2, 206: 3).

### S7. Decorative zones and doors have no place in the contract `resolved`

Corridor, nurses' station, accessible restroom and supply room, and a door per room, are
static markup in the prototype; resizing the floor would leave them misplaced, and the
stories' editor cannot reach them. **Change:** D17: `FloorPlan.zones` (labelled rectangles
without beds, moved and resized like rooms in the editor) and `Room.door` (side), both in
the contract from F3.

### S8. Bed sections can be dragged freely and rotated in the design's editor `resolved`

US 1.2 asks for bed subdivisions "pleine hauteur ... plutôt que de placer des icônes de
mobilier détaillées"; the design's edit mode lets a bed be dragged anywhere in its room and
rotated by 90°, which turns sections back into furniture and breaks the full-height
display of US 2.2. **Change:** registered as Q4; the developer answered on 2026-12-04: no drag
and drop, a room is subdivided into one section per bed.

### S9. The design cannot remove a bed or a room `resolved`

US 1.2 asks to add or remove bed subdivisions. **Change:** none to the plan: A4 keeps
"remove the last bed section" (refused when occupied) and "delete an empty room"; the
design should gain these controls (a "- Bed" next to "+ Bed", a delete icon on the room
header in edit mode).

### S10. Floor resizing from the right, bottom and bottom-right only `resolved`

The plan said "edges and corners". **Change:** A4 follows the design: the floor's origin
stays fixed, handles on the right edge, bottom edge and bottom-right corner; rooms resize
from their bottom-right corner (minimum 180 x 160) as in the design, plus edge handles
only if time allows.

### S11. Distance readability of the labels `resolved`

US 2.2 asks for large room titles and large bold bed numbers readable from the nurses'
station. In the design, bed codes are 16 px and room titles 20 px before the stage scaling
(0.95 at most on a 1280 px screen), so about 15 px and 19 px on screen. **Change:** A1 starts
from the design's sizes and adjusts them during testing on the nurses' station screen, as
the developer decided on 2026-12-04 (a fixed floor of 24 px and 28 px was proposed and
dropped).

### S12. One badge style for moderate and high risk `irrelevant`

Both levels show the same `warning-container` circle; the level appears in the card text
("High Risk · 82%"). US 2.2 requires a badge for both, not a distinction. No change.

### S13. Edit toolbar position and content `resolved`

Centred at the top, with "Add Room", "Save", "Cancel"; the pencil turns teal while active.
**Change:** architecture places this toolbar inside the canvas (canvas track); A4 follows the
design.

### S14. Zoom buttons, zoom percentage, "Reset View" and idle countdown `resolved`

Not in the stories nor the contract. **Change:** the canvas renders this bottom-right HUD
itself (it owns the view state); contract gains `idleResetPaused` (the shell pauses the reset
while a drawer or dialog is open, as the design does) and the default idle delay becomes
15 s with a visible countdown (US 2.3 leaves the delay open).

## Shell and panels

### S15. HUD layout `resolved`

Top-left brand, floor badge and ward summary ("5 occupés · 3 libres · 1 alerte"); top-right
search and icon buttons; bottom-left legend, simulate button, sound toggle; bottom-right
floor selector. **Change:** architecture gains a "Screen layout" section with the owner of
each area; B2 builds the shell's areas.

### S16. Floor selector is a vertical button stack, not a dropdown `resolved`

US 2.2 gives a dropdown only as an example ("ex. :"). **Change:** B2 follows the design: one
button per floor, only the current floor enabled in Phase 1, alert dot reserved for US 9.4.

### S17. Sound on by default `resolved`

D10 had sound off until enabled. **Change:** D10 amended: on by default as in the design; the
audio context is unlocked by the first click or key press on the page, and the toggle shows
"Son activé" / "Muet".

### S18. A "Simulate Bed-Exit Alert" button on the dashboard itself `resolved`

Besides the admin panel's simulator (US 5.4), the bottom-left HUD has a one-click button.
**Change:** the simulation endpoint accepts an optional `bedId`; without it the backend picks
the first occupied bed under supervision without an active alert. B5 adds the HUD button.

### S19. Search covers patients, rooms and beds `resolved`

US 2.4 names patients only. **Change:** B6 searches patient name, patient ID, room number and
bed label; a room or bed result centres the plan without opening a drawer when the bed is
empty.

### S20. Admin panel and onboarding are centred dialogs `resolved`

The plan had the admission form in the side panel. **Change:** B3 uses a `Dialog`; B2 and B5
build the admin `Dialog` with "Ouvrir le mode édition" (same action as the pencil) and the
simulator.

## Patient data and behaviour

### S21. Choice lists differ from the model's `resolved`

The design's lists (mobility "Walker / Cane", "Bedbound"; caregiver "24/7 / Part-Time";
lifestyle "Lives Alone / with Family / Assisted Living"; medical conditions and admission
reason as free text; home environment as a single choice; sex with "Other") do not match
the closed lists the model needs (`backend/risque_chute/choix.py`) nor US 3.1's values.
Free text cannot be scored. **Change:** D18: forms use the closed lists of
`frontend/src/lib/choix.ts` and the values of US 3.1 (home environment multi-choice, sex
Femme / Homme); the design's field order and grouping are kept. The Stitch screen should be
updated to these values.

### S22. Patient ID and full name are both collected `resolved`

The proposal stored only an identifier in `Patient.name`. **Change:** architecture stores the
full name in `Patient.name` and the patient ID in the admission data; both are searchable
and shown (fictional data only).

### S23. A staff-set "Mobility Protocol" and an editable risk level `resolved`

The design separates the model's risk level (shown as "Auto-Evaluated" but in an editable
select) from a mobility protocol chosen by staff (Supervision Required with bed-exit alarm,
Two-Person Assist, Independent). US 5.1 speaks of a patient whose *instruction* ("consigne")
is to get up only under supervision. **Change:** D16: the protocol is stored per stay,
defaulted from the risk level at admission (moderate or high: supervision required) and
editable; alerts fire when the protocol is Supervision Required or Two-Person Assist; the
risk level stays read-only (model output). D8 and D9 updated.

### S24. Clinical notes are a timestamped list `resolved`

The proposal had one free-text notes field. **Change:** the episode stores `notes` as a list of
`{at, text}`; `POST /api/patients/{id}/notes` appends one; B4 builds the Clinical Notes
card.

### S25. Assess before saving at admission `resolved`

"Assess Fall Risk" shows the result before "Complete Onboarding & Assign Bed". **Change:**
`POST /api/lits/{bed_id}/admission/evaluation` computes the risk without saving; B3 builds
the two-step dialog. The LLM care plan in the same button is Phase 2 (US 6.2).

### S26. No alert history in the Alert View `resolved`

US 4.2 requires active alerts and their history. **Change:** none to the plan: B5 keeps a
history list under the active-alert card; the design should gain it.

### S27. Later-phase features and English copy in the screen `resolved`

Home care map, AI briefing, patient list, LLM chat tab, intercom card, LLM resolution card,
Mistral key, RAG documents, multi-floor builder. Copy is in English. **Change:** D18: Phase 1
renders none of these (no dead buttons); each phase step adds its part following the
design. UI copy is French (the stories, README and users are French), translated from the
design's labels; "ROOM 201" stays as US 2.2 writes it.

### S28. The prototype numbers alerts by counting active ones `irrelevant`

Its mock code (`ALERT-` + number of active alerts) would reuse codes; US 5.2 asks for a code
incremented at each new alert, which the backend sequence (D7) does. Prototype logic only.
