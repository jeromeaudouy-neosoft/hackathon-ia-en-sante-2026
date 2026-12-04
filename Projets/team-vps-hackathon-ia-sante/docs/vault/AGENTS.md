# Agent Operating Manual - VPS (Veille Prevention et Soin)'s Hackathon IA Santé Vault

> Every agent (Claude Code, Mistral Vibe, any other) reads this file before doing
> anything in this vault. It is the single source of truth for how agents operate here.
> `_CLAUDE.md` only points here, for the tools that look for that name.

---

## Vault Identity

- **Owner:** VPS (Veille Prevention et Soin)
- **Project:** Hackathon IA Santé
- **Preset:** builder
- **Mode:** personal
- **Vault style:** obsidian
- **Primary purpose:** Projects, dev logs, architecture, debugging
- **Location:** `docs/vault/` inside the Hackathon IA Santé repository (`OBSIDIAN_VAULT_PATH`)

---

## Shared and private

The vault sits inside a git repository. `.gitignore` (repository root) keeps everything
private except these shared paths, which are pushed with the repository:

| Shared path | Purpose |
|---|---|
| `AGENTS.md`, `_CLAUDE.md`, `.claude/CLAUDE.md` | This manual and its pointers, so every clone carries the rules |
| `Home.md`, `Bases/` | The dashboard and the Obsidian Bases views (queries only, no note content) |
| `Architecture/` | Architecture notes of the repository's code (`/obsidian-architect`) |
| `Proposals/` | The repository's design proposals; rules in `Proposals/AGENTS.md` |
| `Boards/Proposals.md`, `Boards/Proposals_tasks/` | The Proposals board and its status cards |
| `Templates/` | Note templates |
| `Pitfalls/` | Permanent lessons for agents |
| `.obsidian/app.json`, `.obsidian/community-plugins.json` | Editor settings |

Everything else is private, and so is any new folder until `.gitignore` names it.

**No secrets in a shared path**: no credentials, tokens, API keys, passwords, private
keys, connection strings with credentials, private hostnames or addresses, or personal
data. Name where a secret lives instead ("the token in the skill's `.env`"). If one slipped
in, stop and tell the owner the file and, if committed, the commit; never rewrite history
without the owner's agreement and never rotate a secret unless the owner explicitly asks.

---

## Folder Map

| Folder | Purpose |
|---|---|
| `Daily/` | One note per day. Named `YYYY-MM-DD.md` |
| `Projects/` | Active and archived projects |
| `Proposals/` | Design proposals of the repository (shared, see below) |
| `People/` | One note per person |
| `Companies/` | Companies I track - clients, vendors, counterparties |
| `Tools/` | Software and services in use |
| `Dev Logs/` | Narrative write-ups of a dev session, one note per session (`YYYY-MM-DD - Description.md`), project-tagged: what was built or fixed, why, what is left. Written by `/obsidian-log` |
| `Architecture/` | System design and architecture notes. Layout of every such folder: an `Overview.md` entry point plus one note per topic, named after the topic alone (`Request flow.md`, no `Architecture - ` prefix); always link them by full path, since names repeat across folders. `/obsidian-architect` refreshes keep this layout |
| `Debugging/` | Bug investigations and root-cause notes |
| `Boards/` | dotpm boards: `Proposals.md` and its status cards are shared |
| `Bases/` | Obsidian Bases views (Daily, People, Projects, Tasks) |
| `Knowledge/` | Reference material |
| `Tasks/` | Private standalone task notes |
| `Ideas/` | Captured ideas - graduate to projects when ready |
| `Templates/` | Note templates (shared) |
| `Pitfalls/` | Permanent lessons for agents, one note per lesson (shared) |
| `Logs/` | The vault's operation log (private): one file per day (`YYYY-MM-DD.md`), one line per vault write (`<command> \| <agent> \| <what changed>`). Skill commands append to it and read the recent days back (`/obsidian-world`, `/obsidian-learn`) |
| `wiki/team/` | The Crew logbook (private), shared by every agent: one file per day, one line per finished job of any kind, in or out of the vault (`time \| agent \| area \| outcome \| evidence`), plus `lessons.md` (peer suggestions, open until the owner keeps or drops them). Agents read new lines through their hooks before a job and add one after it. A vault job is logged both here and in `Logs/` |
| `_trash/` | Deleted notes (Obsidian default) |

---

## Key Files

- **Dashboard:** `Home.md`
- **Proposals board:** `Boards/Proposals.md`

---

## Proposals and tasks

- **A proposal** is design work under `Proposals/<name>/`, governed by
  `Proposals/AGENTS.md`. Its status lives only on its status card,
  `Boards/Proposals_tasks/<name>.md` (`status`: `draft`, `approved`, `pending-review`,
  `implemented`, `rejected`), shown on the Proposals board. Change a status only by
  editing that card's `status` (or by the owner moving the card), and only as
  `Proposals/AGENTS.md` allows. Never use `/obsidian-board` or `/obsidian-task` on the
  Proposals board: they write the old Kanban-plugin format, which dotpm boards do not
  use. dotpm owns its notes: it rewrites their frontmatter and may rename a note after
  its title.
- **A task** is work to do. Tasks are private notes in `Tasks/`; repository work that
  other people should see belongs in the repository's issue tracker, not in the vault.
  Never move a proposal's status through a task.

---

## Auto-Save Rules

Agents auto-save the following **without asking**:
- Decisions made in conversation → relevant project note + daily note
- New people mentioned → People/ (create stub if needed)
- Tasks assigned or committed to → a task note in `Tasks/`
- Dev work done → Dev Logs/ + project note + daily note
- Completed tasks → mark the task note done

Agents **ask before saving**:
- Anything with personal financial data
- Anything involving deleting or archiving an existing note
- Anything written to a shared path that is not a proposal document the current work requires

---

## Naming Conventions

- Daily notes: `YYYY-MM-DD.md`
- Dev logs: `YYYY-MM-DD - Description.md`
- People: Full name (e.g. `Jane Smith.md`)
- Pitfalls: the lesson as a short sentence (`Never batch remote git calls.md`)
- Archive prefix: `_archived_`

---

## Propagation Rules

| Event | Also update |
|---|---|
| New project | Project note + today's daily note |
| Task done | Its task note + project note + daily note |
| Dev session | Dev Logs/ + project note + daily note |
| Person interaction | Daily note + their People/ note |
| Decision made | Project note (Key Decisions) + daily note |

---

*Based on the obsidian-second-brain bootstrap manual (preset: builder), rewritten for every
agent. Rendered from project-template; refresh it with `copier update`.*
