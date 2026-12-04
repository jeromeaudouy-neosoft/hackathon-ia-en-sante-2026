---
type: proposal-notes
date: 2026-12-04
tags: [proposal]
ai-first: true
proposal: "[[Proposals/floor-plan-dashboard-proposal/description|floor-plan-dashboard-proposal]]"
---
# Notes

## For future agent

Observations on the floor-plan-dashboard proposal, recorded on 2026-12-04: the AI agent's
review of its own specs and plan against the user stories and the code. Points that need
the developer's decision are in `open-questions.md`; points settled by a decision cite it.

## Review of the specs against the user stories and the code (2026-12-04)

Settled by a decision or a question:

- **Model inputs (US 3.2)**: Sex is not in the training data and "Falls in 12 months" would
  leak the model's target. D8 keeps the trained model and exports the new datapoints for a
  later retraining spike (Q1).
- **Medications (US 3.1 vs 8.1)**: collected at admission from the closed list in Phase 1
  (Q2, D8).
- **Old interface**: kept at `/suivi` during Phase 1, removed in I2 (Q3, D5).
- **US 5.1 "patient sous restriction"**: read as "under bed-exit monitoring", which US 3.2
  defines (moderate or high risk); D8, D9.
- **US 5.4 simulator through "exactly the same pipeline"**: same function, separate
  endpoint without API key, because a browser cannot hold the sensor key; D9.

Interpretations taken without a question, which the developer may overturn at review:

- **US 4.2 lists the bed number among editable fields.** Editing it would move the patient
  to another bed (a transfer), which no story describes; Phase 1 shows bed, sector and
  care setting read-only. A transfer is discharge plus admission until a story asks for it.
- **US 1.2 "ajouter ou supprimer des subdivisions"**: only the last bed section of a room
  can be removed, so an occupied bed is never relabelled (D6).
- **US 2.3 "période d'inactivité définie"**: 15 s as in the Stitch design, with a visible
  countdown, a prop of the canvas (`idleResetMs`), paused in edit mode and while a drawer
  or dialog is open.
- **US 4.1** has no acceptance criteria; the plan uses its sentence as the criterion (80 %
  panel from the right, 20 % of the plan visible).
- **"ID patient" and name**: the design collects both; the full name goes in
  `patients.name` (so `/suivi` keeps showing new patients), the ID in the admission data;
  an active duplicate ID is refused.
- **Mobility protocol** (D16): the design's staff-set protocol, defaulted from the risk
  level, decides who raises alerts; the risk level itself is read-only although the design
  shows it in an editable select.
- **Label sizes** (audit S11): the design's bed codes (about 15 px on a laptop screen at
  default fit) may be small for reading from the nurses' station; sizes are adjusted during
  testing (developer, 2026-12-04).

Risks worth knowing:

- **No authentication** (RBAC off in the POC, US global note): `POST /api/demo/reset` and
  the simulator are open to anyone who reaches the backend, as `reset` already is today
  (`CONTEXTE.md`, "Pistes non faites"). Acceptable for a demo on fictional data only.
- **SSE behind Coolify's proxy** is the main deployment unknown; I1 tests it on Coolify
  before the demo, and D3 lists the headers and keep-alive that usually fix buffering.
- **Browser audio** needs one click per page load before the first beep (D10); the demo
  script starts by enabling sound.
