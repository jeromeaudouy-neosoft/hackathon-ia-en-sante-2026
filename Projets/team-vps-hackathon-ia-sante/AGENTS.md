# Hackathon IA Santé: agent instructions

Instructions for every AI agent working in this repository (Claude Code, Mistral Vibe,
any other).

## Project

Veille (VPS, Veille Prévention et Soin): a fall-prevention demo app for care homes.
Fictional data only; no real health data. See `README.md` (in French) and `CONTEXTE.md`.

- `backend/`: FastAPI + SQLAlchemy on PostgreSQL (`main.py`), plus the fall-risk model
  routes (`risque_chute/`). Run: `cd backend && .venv/bin/uvicorn main:app --reload
  --host 0.0.0.0`. Test: `cd backend && .venv/bin/pytest` (SQLite, no database needed).
- `frontend/`: Next.js (App Router) in `src/app/`. Run: `cd frontend && npm run dev`.
  Lint: `npm run lint`.
- `train_model/`: notebooks and the trained `modele_chutes.joblib`. `scikit-learn` stays
  pinned at the training version (1.9.1); encoding changes must be mirrored in
  `backend/risque_chute/encodage.py`, and the choice lists in `risque_chute/choix.py`
  must match `frontend/src/lib/choix.ts` (the tests check both).
- Dependencies: `bash .devcontainer/project_setup.sh` (backend `.venv`, `npm ci`).

Stack rules: `frontend/AGENTS.md`, `backend/AGENTS.md`; quality gate: `bash scripts/check.sh`.

## Dev environment

The repository runs in a JetBrains Gateway dev container (`.devcontainer/`, rendered from
project-template). Agent state (credentials, sessions, memory) lives in the gitignored
`.ai/` folder, bind-mounted to `~/.ai`; it is per developer and per project. Docker is
reachable only through the `dockerproxy` service: reads and start/stop of existing
containers work, creating, exec'ing into or removing containers is refused by design.
A headless Chromium (`/usr/bin/chromium`, `CHROME_PATH`) and its system libraries are
installed for browser checks of the frontend (Playwright: pass it as `executablePath`).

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

## The vault

`docs/vault/` is an Obsidian vault (the `obsidian-second-brain` skill's knowledge base,
`OBSIDIAN_VAULT_PATH`); its operating manual is `docs/vault/AGENTS.md`. `.gitignore` keeps
everything in it private except the shared paths that manual lists. A new folder is
private until `.gitignore` names it.

- **No secrets in any shared vault path**: no credentials, tokens, API keys, passwords,
  private keys, connection strings with credentials, private hostnames or addresses, or
  personal data. A shared note names where a secret lives instead ("the token in the
  skill's `.env`").
- If a secret slipped into a shared path, stop and tell the developer the file and, if
  committed, the commit. Not committed: remove it. Committed but not pushed: rewrite the
  local history so no commit holds it, only after the developer agrees. Pushed: the
  developer decides. Never rotate a secret unless the developer explicitly asks.
- Rename or move tracked files and directories with `git mv`, never a plain `mv`, so git
  records the change as a rename and keeps the files' history linked.

## Proposals and Plans

**All plans and proposals MUST follow the guidelines in
[docs/vault/Proposals/AGENTS.md](docs/vault/Proposals/AGENTS.md).**

**Directory Structure:**
- Each proposal is a directory directly under `docs/vault/Proposals/`, named in kebab-case
  without any status prefix: `feature-name-proposal/`. The name never changes with the
  status.
- Required: `description.md` (title, frontmatter, description, reasons, links to all
  artifacts and related proposals)
- Created before review: `plan.md` (AI implementation plan, testing strategy, migration
  path) and `specs/requirements.md` (user stories, acceptance criteria)
- Optional: `decisions.md`, `open-questions.md` (registry of open design questions),
  `notes.md`, `specs/architecture.md`, `resources/`, `audits/` (timestamped adversarial
  reviews of the proposal docs, not the implementation), `reviews/` (reviews of the
  implementation)
- Every Markdown document carries YAML frontmatter (`type`, `date`, `tags`, `ai-first`, and
  `proposal` linking its `description.md`); `description.md` holds the proposal-level
  fields (`status` linking the card, `author`, `related`)
- **Status**: each proposal has one dotpm status card,
  `docs/vault/Boards/Proposals_tasks/<name>.md`, whose `status` (`draft`, `approved`,
  `pending-review`, `implemented`, `rejected`) and `priority` are the only copies. List
  them with `grep -H '^status:' docs/vault/Boards/Proposals_tasks/*.md`.
  `python3 scripts/check_proposals.py` keeps proposals and cards paired (CI runs it).

**Workflow (status lifecycle):**
- **Draft**: requirements and specs are being defined; specs come either from the AI agent
  or from the developer. The AI agent MUST always ask which
- **Approved**: the developer has explicitly approved the complete draft (specs and final
  implementation plan); the AI agent may now implement
- **Pending Review**: the AI agent has finished coding the solution; the implementation
  awaits the developer's review (moved here automatically by the AI agent)
- **Implemented**: the developer has reviewed and approved the implementation
- **Rejected**: terminal state
- When a proposal's status changes, set the `status` of its card (or move the card on the
  Proposals board); no folder, link or other file changes

**Hard Rules for AI Agents:**
- Never move a proposal forward from Draft status unless the developer has explicitly
  approved the draft (specs and final plan); the AI agent never sets `Approved` itself
- Audit gate: if any audit in a proposal's `audits/` directory has issues not marked as
  resolved, debunked, or irrelevant, the proposal MUST NOT move to `Approved`, even when
  explicitly prompted by the user; audit issues are resolved by updating the audit file
  itself, never by overriding the gate in chat
- Open-questions gate: any question in a proposal's `open-questions.md` not marked
  `resolved` or `dismissed` blocks the move to `Approved` the same way; the answer itself
  lands in the document it belongs to, and the entry records the outcome with a link
- Never begin implementing a proposal that is not in Approved status
- After finishing coding the solution, the AI agent automatically moves the proposal to
  Pending Review and asks the developer to review the implementation; the AI agent never
  sets `Implemented` itself, which requires explicit developer review approval
- If the developer defines the specs themselves, the AI agent first asks whether they want
  it to do some research and suggest potential approaches in `decisions.md`; it then
  generates the baseline documentation, notifies them, and waits until they say the specs
  are done; it then reviews and validates the design, raises any issues found, and only
  generates the remaining documents (including `plan.md`) if no blockers remain
