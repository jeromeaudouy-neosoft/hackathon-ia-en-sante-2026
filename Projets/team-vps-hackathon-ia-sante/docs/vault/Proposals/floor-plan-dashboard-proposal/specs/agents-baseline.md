---
type: proposal-spec
date: 2026-12-04
tags: [proposal, agents, code-quality]
ai-first: true
proposal: "[[Proposals/floor-plan-dashboard-proposal/description|floor-plan-dashboard-proposal]]"
---
# Agents baseline: rules of engagement and minimum code quality

## For future agent

Draft contents of the agent instruction files the developer asked for on 2026-12-04
(decision D15 in `decisions.md`). Plan step F1 copies them into the repository: a new
section of the root `AGENTS.md`, additions to `frontend/AGENTS.md`, a new
`backend/AGENTS.md`, and the Claude Code import files. Until then this document is the
proposal text to review, not a rule in force.

## Where each part goes

| File | Change |
|---|---|
| `AGENTS.md` (root) | New section "Rules of engagement" (below), placed after "Dev environment"; "Project" gains the line "Stack rules: `frontend/AGENTS.md`, `backend/AGENTS.md`; quality gate: `bash scripts/check.sh`." |
| `frontend/AGENTS.md` | "Frontend quality bar" appended after the Next.js blocks, which `next dev` rewrites and must stay untouched |
| `backend/AGENTS.md` | New file: "Backend quality bar" |
| `frontend/.claude/CLAUDE.md`, `backend/.claude/CLAUDE.md` | New: one line `@../AGENTS.md`, so Claude Code loads the stack rules when working in that directory |
| `scripts/check.sh` | New: the quality gate the rules refer to |

## Root `AGENTS.md`: "Rules of engagement"

```markdown
## Rules of engagement

Applies to every agent in every directory. Stack rules: `frontend/AGENTS.md`,
`backend/AGENTS.md`.

- **Work from an approved proposal step.** Feature work names its proposal and the plan
  step it implements (for example `floor-plan-dashboard-proposal`, step B3). Work that no
  approved step covers starts as a question to the developer or a proposal, not as code.
- **Stay in your lane.** A plan step lists the paths it owns. Change files outside them
  only when the step says so; the shared contract (`frontend/src/lib/plan/types.ts`,
  `frontend/src/components/ui/`, `frontend/src/styles/tokens.css`, `frontend/src/lib/api.ts`,
  `backend/service/modeles.py`, `backend/service/schemas.py`, the signature of
  `backend/service/evenements.py:publier`, the HTTP API listed in the proposal's
  architecture) changes only additively or with the developer's explicit agreement, and
  the change is called out in the pull request description.
- **One step, one branch, one pull request.** Branch from `main` as
  `<proposal-short-name>/<step-id>-<slug>` (for example `plan/A2-pan-zoom`). Keep pull
  requests reviewable (aim under ~400 changed lines excluding lock files). Never commit
  to `main` directly; never merge your own pull request.
- **Done means the gate passes.** Before declaring work done, run
  `bash scripts/check.sh` and fix every failure; report its result. New logic comes with
  tests (see the stack files); a bug fix comes with a test that fails without it.
- **Ask instead of guessing.** When a user story or the spec is ambiguous, register the
  question in the proposal's `open-questions.md` (self-contained, with the impact of each
  answer) and ask the developer; do not silently pick an interpretation.
- **Record what you decide.** A new dependency, a new pattern, or a deviation from the
  architecture is recorded in the proposal's `decisions.md` with its rationale before or
  with the code.
- **Keep the docs true.** When behaviour, commands or setup change, update `README.md`
  (French, for users) and `CONTEXTE.md` (French, for contributors) in the same pull
  request.
- **Fictional data only.** Never enter, generate or commit real patient data; seeds and
  fixtures are invented. No secrets in code, fixtures or docs (see "The vault").
- **Report faithfully.** Say what was run and what failed; never describe unrun checks as
  passing.
```

## `frontend/AGENTS.md`: "Frontend quality bar"

```markdown
## Frontend quality bar

Gate: `npm run lint`, `npm run format:check`, `npm run typecheck`, `npm test` (all run by
`bash scripts/check.sh`).

### Next.js

- Next.js here is newer than most training data: read the guide in
  `node_modules/next/dist/docs/` for any API you use (see the block above).
- Server components by default; `"use client"` only on components that need state,
  effects or browser APIs, as low in the tree as possible.

### Component layers (reusable by construction)

- `src/components/ui/`: domain-free primitives (no patient, bed or alert notion), data in
  props only, no fetching. They wrap `react-aria-components`; feature code never imports
  `react-aria-components` directly.
- `src/components/<feature>/`: domain components composed of primitives; presentational
  by default (props in, callbacks out). Data access only through hooks from `src/lib/`.
- `src/app/**/page.tsx`: thin pages that call hooks and compose features.
- Imports go downwards only: page → feature → ui. A feature never imports another
  feature's internals, only its public component.
- Before writing a component, look for an existing primitive; extend it with a prop
  rather than copying it. A pattern used twice becomes a primitive.

### Component conventions

- One component per file, named export, file named after the component
  (`RiskBadge.tsx`), props type exported as `RiskBadgeProps`; variants as props
  (`variant="destructive"`), never as class names passed in by the caller.
- Styling with Tailwind classes built on the design tokens of `src/styles/tokens.css`
  (the Stitch "WardWatch" design system); no raw colour values, no arbitrary values
  (`bg-[#004352]`, `w-[37px]`) when a token exists, no new global CSS. Inline `style` only
  for computed geometry (plan coordinates).
- Visual reference: the Stitch screen recorded in the proposal's
  `resources/stitch-abstract-floorplan.md`; copy is French.
- Accessible by default: interactive elements are real buttons, links or React Aria
  widgets; every icon-only control has an accessible label; colour is never the only
  signal (risk and alert badges carry text or an icon).
- A new primitive is added to the catalogue page `/dev/ui` with its states.
- Soft limit of ~250 lines per file; split before exceeding it.

### TypeScript and logic

- `strict` stays on; no `any`, no non-null assertions (`!`) without a comment saying why
  it holds; no `@ts-ignore`.
- Domain logic lives in pure functions under `src/lib/` and has Vitest tests next to it
  (`bedViews.test.ts`); components stay thin.
- API types mirror the backend's Pydantic schemas; the only HTTP client is
  `src/lib/api.ts`.
- UI text is in French; identifiers follow the file they live in.

### Formatting

- Prettier owns formatting (`npm run format`); new files use LF. `src/app/suivi/` is
  excluded (CRLF, legacy).
```

## `backend/AGENTS.md`: "Backend quality bar"

```markdown
# Backend quality bar

Gate: `.venv/bin/ruff check .`, `.venv/bin/ruff format --check .`, `.venv/bin/pytest`
(all run by `bash scripts/check.sh`). Tests use SQLite; no database needed.

### Structure

- New features live in a package per domain (`service/` for the floor plan, admission,
  alerts, events, documents; `risque_chute/` for the model), each with its `APIRouter`,
  Pydantic schemas and plain functions; `main.py` only wires routers, the database and
  the lifespan.
- Route handlers are thin: validate (Pydantic), call a plain function, return a schema.
  Business rules (who gets an alert, which bed is free) live in plain functions testable
  without HTTP.
- Every request body and response has a Pydantic model; no raw `dict` in or out of a
  route. Field names are exposed in camelCase to the frontend through aliases, as in
  `main.py:PatientOut`.

### Data

- No migrations exist: never add a column to an existing table. New data goes in a new
  table (created by `create_all`) or in the episode JSON (`CONTEXTE.md`).
- Changing JSON stored in a column means assigning a new object (copy, modify, assign),
  as `main.py:create_assessment` does; in-place mutation is not persisted.
- `seed_demo` and `POST /api/demo/reset` cover every table.

### Model

- The encoding exists in three places and `scikit-learn` stays at 1.9.1; the choice lists
  in `risque_chute/choix.py` match `frontend/src/lib/choix.ts` (`CONTEXTE.md`, "Règles à
  respecter").

### Quality

- Type hints on every function signature.
- Each route has at least one pytest test for its success path and one for each error
  status it can return.
- Errors are `HTTPException` with a French `detail` message for the user.
- No secrets or URLs with credentials in code; configuration comes from environment
  variables with development defaults, documented in `backend/.env.example`.
- Ruff owns formatting and import order.
```

## `scripts/check.sh`

Runs, in order, stopping at the first failure and naming it: backend `ruff check`,
`ruff format --check`, `pytest -q`; frontend `npm run lint`, `npm run format:check`,
`npm run typecheck`, `npm test`. `frontend/package.json` gains the scripts `format`,
`format:check` (Prettier), `typecheck` (`tsc --noEmit`) and `test` (`vitest run`). CI
(`.github/workflows/ci.yml`) installs both stacks and runs the script.
