---
type: proposal-open-questions
date: 2026-12-04
tags: [proposal, open-questions]
ai-first: true
proposal: "[[Proposals/floor-plan-dashboard-proposal/description|floor-plan-dashboard-proposal]]"
---
# Open questions

## For future agent

Registry of the design questions of the floor-plan-dashboard proposal that only the
developer can settle, opened on 2026-12-04. Each entry is `open`, `resolved` or
`dismissed`; any `open` entry blocks the move to Approved. Each one states a recommendation
and what each answer changes.

## Q1. Which fields does the fall-risk model score at admission (US 3.2)? `resolved`

**Outcome (2026-12-04): `resolved`, option A plus an export.** The developer chose A and
asked that the new datapoints be kept so a later spike can retrain the model on them:
they are stored as structured values and exported by
`GET /api/admin/export/admissions.csv`. Recorded in `decisions.md` (D8), `plan.md` (B3,
"Follow-ups outside this plan") and a note under US 3.2 in `specs/requirements.md`.

**Context.** US 3.2 says the risk is computed from Age, Sex, Falls in 12 months, Mobility,
Medical history and Reason for admission. The model in use
(`backend/risque_chute/`, a logistic regression trained on the 30 fictional patients of
`train_model/Hackathon_Chutes_30_patients.csv`) takes age, weight, medical history,
way of life, medications, caregiver presence, days in hospital, reason for admission,
mobility and observed signals. The CSV has no sex column. Its target ("the patient has
already fallen") is derived from the `Historique médical` column, which holds the fall
history: the falls count is the answer the model is trained to guess.

**Options.**

- **A (recommended): keep the model's inputs.** The admission form records Sex and Falls
  in 12 months and the profile shows them, but the model does not use them; US 3.2's input
  list is reworded to "the profile fields the model was trained on". No model work; the
  demo works as soon as step B3 lands.
- **B: retrain with Sex and Falls in 12 months.** Needs new columns in the fictional CSV,
  a new target that is not derived from the fall history (otherwise the falls input leaks
  the target and the model scores near-perfectly on nonsense), the encoding changed in
  its three places (`CONTEXTE.md`, rule 1) and retraining. Roughly a day of data and
  notebook work outside both tracks, and the 30-patient dataset makes any result
  indicative only.
- **C: add Falls in 12 months as a rule on top of the model** (for example any fall in
  12 months raises the level to at least `modéré`). Small backend change in step B1;
  clinically plausible but an invented rule, to be labelled as such in the UI.

## Q2. Are current medications entered at admission in Phase 1 (US 3.1 vs US 8.1)? `resolved`

**Outcome (2026-12-04): `resolved`, option A.** Phase 1 admission collects medications
as tags from `TRAITEMENTS`. Recorded in `decisions.md` (D8), `specs/architecture.md`
(admission data), `plan.md` (B3) and a note under US 3.1 in `specs/requirements.md`.

**Context.** US 3.1 postpones the "current medications" field to Phase 2 (US 8.1). The
model already uses medications: five risk classes (`Med_sedatif`, `Med_hypotenseur`,
`Med_anticoagulant`, `Med_antidiabetique`, `Med_neurotrope`) and the medication count,
fed from the closed list `TRAITEMENTS` in `backend/risque_chute/choix.py`, which the
current form already offers. The developer's Stitch design (screen "Abstract Room
Floorplan", `resources/stitch-abstract-floorplan.md`) shows a "Current Medications" field
in the admission dialog and the profile, as tags with free entry and quick-add presets
(hydrochlorothiazide, métoprolol, fentanyl, insuline, donépézil), which is US 8.1's
Phase 2 behaviour.

**Options.**

- **A (recommended): a medication field at admission in Phase 1, limited to the closed
  list.** Shown where the design puts it, as tags picked from `TRAITEMENTS`; US 8.1 then
  allows free entries (Phase 2, step P2). Costs one multi-select in step B3.
- **B: follow US 3.1 literally.** Every Phase 1 patient is scored as taking no medication,
  which lowers every risk (sedatives and blood-pressure drugs weigh in the model) until
  Phase 2; the demo's risk badges are less convincing.

## Q3. When is the old interface (`/suivi`) removed? `resolved`

**Outcome (2026-12-04): `resolved`, option A.** Removed at the end of Phase 1; its backend
routes stay. Recorded in `decisions.md` (D5) and `plan.md` (I2).

**Context.** Decision D5 moves today's single-page app (`frontend/src/app/page.tsx`:
assessments every 14 days, team meeting with prevention actions, archives, photo and
emergency contact profile) to `/suivi` so nothing is lost while the floor plan becomes the
home page. No user story covers these features; the new interface is built from scratch
(D14).

**Options.**

- **A (recommended): remove it at the end of Phase 1** (step I2), once the demo runs on
  the floor plan. The backend routes it alone uses (`/api/patients/{id}/assessments`,
  `/actions`, `/restore`, `/profile`) stay until a later proposal decides, since removing
  them touches the database seed and tests.
- **B: keep it as a secondary page** linked from the shell. Costs nothing now, but the
  colleague must keep its patient model in sync with admission changes (it reads `name`,
  `room` and the episode JSON).
- **C: remove it in the foundation step.** Cleanest code, but assessments and meetings
  disappear from the demo immediately.

## Q4. May bed sections be dragged and rotated inside a room in edit mode? `resolved`

**Outcome (2026-12-04): `resolved`, option A.** The developer: drag and drop is not part
of the simplified design; a room is simply subdivided into one section per bed. The
contract keeps `BedSection` as `{id}`. Recorded in `plan.md` (A4) and
`resources/stitch-abstract-floorplan.md`.

**Context.** US 1.2 lets the administrator add or remove bed subdivisions in a room, "1, 2
ou 3+ sections pleine hauteur par chambre ... plutôt que de placer des icônes de mobilier
détaillées", and US 2.2 displays beds as full-height sections separated by dashed lines.
The Stitch design's edit mode (`resources/stitch-abstract-floorplan.md`, "Edit mode") also
lets a bed be dragged anywhere inside its room (snapped to 10 px) and rotated by 90°; once
one bed is moved, the room switches from equal full-height columns to free-standing 112 px
bed tiles. Raised by `audits/2026-12-04-stitch-design-review.md`, finding S8.

**Options.**

- **A (recommended): follow the stories, no free bed placement.** Bed sections stay equal
  full-height columns; the editor adds and removes them (step A4). The contract keeps
  `BedSection` as `{id}` with no position. The Stitch screen's drag and rotate controls are
  dropped.
- **B: follow the design.** `BedSection` gains optional `x`, `y`, `rotation`; the canvas
  renders two room layouts (columns, or free tiles once a bed moves); A4 adds bed drag and
  rotate, and `validatePlan` checks beds stay inside their room. Roughly one more day on
  Track A, a shared contract change before F3 is merged, and US 1.2 and US 2.2 reworded.
