---
type: proposal-resource
date: 2026-12-04
tags: [proposal, design, stitch]
ai-first: true
proposal: "[[Proposals/floor-plan-dashboard-proposal/description|floor-plan-dashboard-proposal]]"
---
# Design reference: Stitch "WardWatch - Abstract Room Floorplan"

## For future agent

Inventory of the UX design the developer made in Google Stitch, read on 2026-12-04 through
the Stitch MCP server: project "FallGuard AI Dashboard", screen "WardWatch - Abstract Room
Floorplan", and the project's design system "WardWatch - Design System". The developer said
this screen is the only relevant one; the project's two other screens ("Floorplan
Dashboard", "Architectural Floorplan") are earlier iterations and are ignored. The screen is
a clickable HTML prototype (Tailwind CSS from a CDN, inline JavaScript, English copy, mock
data). This note records what it shows so the proposal does not depend on access to Stitch;
re-read the screen if it changes. The cross-check against the proposal is
`audits/2026-12-04-stitch-design-review.md`.

## Screen layout

A full-bleed floor-plan viewport (pan and zoom on a CSS-transformed stage) with floating
"HUD" controls (frosted glass: white at 80-85 % opacity, `backdrop-blur-md`, 1 px border):

| Area | Content |
|---|---|
| Top left | Brand ("WardWatch" with a shield icon), floor badge ("Floor 2 · Ortho & Geriatric"), ward summary ("5 Occupied · 3 Available · 1 Active Alert"), mode switch "Hospital Ward / Home Care Map" and "Back to City Map" (Phase 3, US 10.x) |
| Top right | Search field ("Search patient, room, or bed...") with a results dropdown below it; icon buttons: AI shift briefing (Phase 3, US 9.6), patient list (Phase 2, US 7.1), pencil (edit mode, US 1.1), gear (admin, US 1.1) |
| Top centre (edit mode only) | Edit toolbar: "Floorplan Edit Mode" label, "Add Room", "Save", "Cancel" |
| Bottom left | Legend (Occupied, Empty "Click to Onboard", Fall Risk, Bed-Exit Alert); "Simulate Bed-Exit Alert" button (alerts the first occupied bed without an alert); sound toggle ("Beep On" / "Muted", on by default) |
| Bottom right | Floor selector as a vertical stack of buttons (F3 Neuro, F2 Ortho active, F1 Acute) each with a hidden red alert dot (US 9.4); below it zoom out, zoom percentage, zoom in, "Reset View", and an "Auto-reset 15s" countdown badge |

## Floor plan

- **Floor**: 1040 x 680 px, white, outlined. Fixed decorative areas besides rooms: an
  east-west corridor band (y 266-406, dashed outline), a "Nurses' Station" at its left end,
  "ADA RR" (accessible restroom) and "Supply" rooms in a left service column, wall
  openings. These are static markup, not part of the editable room data.
- **Rooms**: six, `Room 201`-`Room 206`; top row three rooms of 340 x 256 with the door at
  the bottom, bottom row three rooms of about 304 x 265 offset 118 px from the left with
  the door at the top. A room has a header (room name, Archivo 20 px bold uppercase) and a
  door drawn as an SVG quarter arc. Mock beds: 201 has 2, 203 has 2, the others 1 each
  (8 beds, 5 occupied).
- **Bed sections**: the room body is a grid of 1, 2 or 3 equal full-height columns
  separated by a 2 px dashed vertical line. Each section is a `<button>` card:

| State | Look |
|---|---|
| Empty | Light grey (`surface-container` at 65 %); bed code top left (Source Code Pro 16 px bold); "Empty" and "Click to Onboard" at the bottom |
| Occupied | Teal fill (`primary` #004352), white text; bed code top left; patient name and "High Risk · 82%" at the bottom; for moderate or high risk a 44 px circular badge top right (`warning-container` #FFE8CC, warning icon, 2 px border) |
| Alert | Whole card pulses between #BA1A1A and #93000A with a red glow (keyframes `bedAlertPulse`, 1.1 s, infinite); bell icon in the same 44 px circle (`error-container`); a centred pill with the code (`ALERT-01`, Source Code Pro 20 px bold, `error-container`); patient name at the bottom |
| Selected | 2 px inset teal ring |

- **Pan and zoom**: drag to pan, wheel and pinch to zoom (scale 0.25-2), zoom buttons,
  "Reset View" fits the floor; after 15 s without interaction, and only when no drawer or
  dialog is open, the view resets. Opening a patient centres its bed in the left 20 % strip
  at a scale of 0.32-0.65.
- **Edit mode** (pencil): the pencil turns teal, a 20 px teal grid appears, rooms get a
  ring and can be dragged (snapped to 20 px), resized from their bottom-right corner (min
  180 x 160), and gain an "+ Bed" button in their header; the floor resizes from its right
  edge, bottom edge and bottom-right corner. Beds can also be dragged freely inside a room
  (snapped to 10 px) and rotated by 90°; the developer dropped this from the simplified
  design on 2026-12-04 (Q4): a room is simply subdivided into one section per bed. There is no way to remove a bed or a room. Save
  keeps the changes, Cancel restores a snapshot.

## Patient drawer (80 %, from the right)

- **Header**: initials avatar, full name, bed code chip ("ROOM 204 · BED B"), risk badge
  ("High Fall Risk"), subline (age, diagnosis, protocol), close button.
- **Tabs**: Patient Data, Documents, LLM Chat (Phase 2), Alert View (red, with a count pill
  when an alert is active).
- **Patient Data**: "Save Profile" button; a risk metric card on top ("Model-Calculated
  Fall-Risk Metric", "82%", "Score 82/100 · Supervised Bed Exits Required", level pill);
  three field groups: *Demographics & Stay* (Patient ID, Full Name, Sex F/M/Other, Age,
  Weight, Care Setting, Sector / Ward and Bed Number read-only, Admission Reason free text,
  Stay Duration), *Clinical & Fall-Risk Profile* (Current Mobility: Independent / Walker or
  Cane / Assistance Required / Bedbound; Falls in Last 12 Months: 0 / 1 / 2+; Active
  Medical Conditions free text; Past Medical History free text; Current Medications as tags
  with free entry and quick-add presets; Mobility Protocol: Supervision Required (Bed-Exit
  Alarm On) / Two-Person Assist / Independent; Fall Risk Level "Auto-Evaluated" as a
  select), *Living & Support Context* (Lifestyle: Lives Alone / with Family / Assisted
  Living; Caregiver Presence: 24/7 / Part-Time / None; Home Environment: single choice
  Single-Level / Multi-Story / Adapted); "Discharge Patient" button. A separate "Clinical
  Notes" card: text area, "Add Clinical Note", list of timestamped notes.
- **Documents**: "Add Document" upload, list of name and date.
- **Alert View**: active alert card (title, "ROOM 204 · BED B · Triggered just now",
  reason, "Dismiss Alert"); room intercom card ("Open Mic", Phase 3, US 9.5); "LLM
  Recommended Resolution" card (Phase 2, US 6.4); when no alert, a green "No Active
  Bed-Exit Alerts" card. No alert history.

## Dialogs

- **Onboarding** (centred modal, click on an empty bed): "Onboard New Patient", "Assigning
  to ROOM 201 · BED B"; read-only Care Setting, Sector, Bed Number; the same three field
  groups as the profile (without protocol and risk level); "Assess Fall Risk & Generate LLM
  Care Plan" shows the risk result before saving; "Cancel" and "Complete Onboarding &
  Assign Bed".
- **Administrator Configuration** (centred modal, gear): "Multi-Floor & Layout Builder"
  (floor select, rename, remove, add: Phase 3), "Visual Canvas Layout" with an "Open Canvas
  Edit Mode" button, "Mistral LLM API Key" and "RAG Protocol Documents" (Phase 2),
  "Simulate Sensor Alert (Demo)" with an occupied-bed select and "Trigger Alert".

## Later-phase panels in the same screen

Admitted Patients Directory drawer (Phase 2, US 7.1-7.2: priority alerts table, filters,
sort), Ward AI shift briefing drawer (Phase 3, US 9.6), Home care city map (Phase 3,
US 10.1-10.2).

## Design system "WardWatch"

- **Colours** (light): primary #004352, primary-container #0F5C6E, secondary #4B626A,
  secondary-container #CEE7F0, tertiary #5C3305, error #BA1A1A, error-container #FFDAD6,
  on-error-container #93000A, warning #8F4F00, warning-container #FFE8CC,
  on-warning-container #5C3200, success #146C43, success-container #D1F2E1, background and
  surface #F8F9FB, surface-container-lowest #FFFFFF, -low #F2F4F5, (default) #ECEEEF,
  -high #E7E8EA, -highest #E1E3E4, on-surface #191C1D, on-surface-variant #40484B, outline
  #70787C, outline-variant #BFC8CC, scrim #000000. A dark palette exists; the screen uses
  light only.
- **Type**: Archivo (display 36/44 700, headline-lg 24/30 600, headline-md 20/26 600,
  title-lg 16/22 600), Commissioner (body-lg 15/22, body-md 14/20, label-lg 13/18 600,
  label-sm 11/16 600), Source Code Pro (mono-md 13/18 500, with tabular numbers) for bed
  codes, IDs, timestamps.
- **Radii**: sm 4, default 8 (buttons, inputs, beds), md 12 (rooms, cards), lg 16 (HUD,
  modals), xl 24, full (pills, avatars).
- **Spacing**: gutter-xs 4, -sm 8, -md 16, -lg 24, -xl 32, section 48, page-margin 24.
- **Motion**: state-change 120 ms ease-out; surface-enter 250 ms
  `cubic-bezier(0.2, 0, 0, 1)`; surface-exit 150 ms `cubic-bezier(0.3, 0, 1, 1)`; alert
  pulse 1.1-1.2 s.
- **Icons**: Material Symbols Outlined.
- **Components** of the design system: Badge (error, warning, success status pills with
  icon), Button (primary, secondary, destructive, disabled, icon, with icon), Card
  (outlined, action, interactive), Input Field (text with hint, search), Tabs (with icon).
- **Voice**: calm, clinical, verb-first buttons, sentence case, monospaced codes.
