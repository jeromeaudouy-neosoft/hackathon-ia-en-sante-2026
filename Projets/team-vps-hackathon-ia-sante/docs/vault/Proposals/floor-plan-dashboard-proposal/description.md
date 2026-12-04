---
type: proposal
date: 2026-12-04
tags: [proposal, frontend, alerts, floor-plan]
ai-first: true
status: "[[floor-plan-dashboard-proposal]]"
author: "Cédric Le Varlet"
related: []
---
# Interactive floor-plan dashboard (Veille)

## Brief

Veille's home page today is a list-based dashboard of patients sorted by the fall-risk
model's score. This proposal turns it into an abstract 2D floor plan of the ward, readable
from across the room: each bed section shows its occupancy, a high-contrast fall-risk badge
and live bed-exit alerts pushed from an under-bed Wi-Fi motion sensor (or a demo simulator),
with admission, patient record and alert handling done from a sliding side panel. The goal
is a hackathon POC that makes the risk model and the alert flow visible at a glance, with a
roadmap toward LLM assistance (Mistral, RAG), medication tracking, multi-floor operation and
home care.

## For future agent

This is the entry point of the floor-plan-dashboard proposal, created on 2026-12-04. The
developer supplied the user stories; the AI agent wrote the research, architecture, agents
baseline and plan. The proposal is a draft: nothing is approved for implementation, and
the open questions block approval.

## Description

The requirements are the team's user stories, grouped by phase:

- **Phase 1, POC** (epics 1-5): visual floor-plan editor (admin), default floor plan with
  6 rooms of 1 to 3 beds, 2D dashboard with pan/zoom and patient search, admission into a
  bed section with model-computed fall-risk metric, discharge, 80 % side panel with Profile,
  Documents and Alerts tabs, real-time bed-exit alerts (sensor API endpoint plus
  WebSocket/SSE push, sequential `ALERT-XX` codes, red blinking, beep) and an admin alert
  simulator using the same pipeline. Role-based access control is off for the POC.
- **Phase 2, MVP / nice to have** (epics 6-8): Mistral API key and RAG documents, AI
  prevention suggestions, per-patient LLM chat that can update the profile, AI-assisted
  alert resolution, ward patient list with an active-alerts table, filters and sorting,
  and current medications feeding the risk model and the LLM.
- **Phase 3, post-hackathon vision** (epics 9-10): users and RBAC, staff-to-room
  assignment, multi-floor plans and cross-floor alerts, live audio intercom to the room,
  AI shift-handover briefing, and a city-wide map of home-care patients.

## Reasons

The fall-risk model already scores each patient at admission, but a sorted list does not
tell a nurse at the station where the at-risk patients are or which bed is raising an
alert right now. A spatial, distance-readable view and real-time bed-exit alerts are what
turns the risk score into an intervention before the fall.

## Approach

A shared foundation comes first: agent rules and a quality gate run by CI, the old
interface moved aside to `/suivi`, a fixed contract between the floor-plan canvas and the
rest of the interface (data types, component props, a stub canvas, sandbox pages), and a
backend serving the default floor plan with stubs for alerts and events. Three tracks then
run in parallel, each building the API routes its features need: the developer builds the
canvas (viewer, pan and zoom, alert visuals, visual editor and plan saving); a second
developer builds the interface (shell, panels, dialogs, admission and risk, discharge,
search, documents); a third builds the alert pipeline (sensor and simulator endpoints,
detection rules, acknowledgement, real-time notifications over Server-Sent Events, the
beep). The frontend is rebuilt on reusable component layers (UI
primitives over React Aria Components, feature components, thin pages), styled with
Tailwind on the tokens of the developer's Stitch design ("WardWatch"), whose "Abstract Room
Floorplan" screen is the visual reference.

## Documents

- [Requirements (user stories)](specs/requirements.md): the developer's user stories,
  three phases
- [Architecture](specs/architecture.md): canvas contract, file ownership, data model,
  HTTP API, real-time events
- [Agents baseline](specs/agents-baseline.md): rules of engagement and minimum code
  quality, to be copied into the `AGENTS.md` files
- [Decisions and research](decisions.md): D1-D19
- [Implementation plan](plan.md): foundation F1-F5, Track A (canvas), Track B
  (interface), Track C (alerts), integration, Phase 2
- [Open questions](open-questions.md): Q1-Q4, all resolved
- [Design reference](resources/stitch-abstract-floorplan.md): what the Stitch screen and
  design system show
- [Audit against the design](audits/2026-12-04-stitch-design-review.md): 28 findings and
  where each landed
- [Notes](notes.md): review observations

## Related proposals

None yet.
