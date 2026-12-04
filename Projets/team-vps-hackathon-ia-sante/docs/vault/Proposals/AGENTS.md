---
type: "proposal-guidelines"
date: 2026-11-21
tags: [proposal]
ai-first: true
---
# Proposal Guidelines

This directory contains proposals for architectural decisions, security plans, and other
significant changes. Each proposal is a **directory** containing several documents, each
with a single responsibility, so developers and AI agents can contribute requirements,
specs, and plans independently.

## Directory Structure

Each proposal lives in its own directory directly under `docs/vault/Proposals/` (the
shared part of the project's Obsidian vault), named in kebab-case without any status
prefix. The name never changes with the proposal's status; the status lives on the
proposal's status card (see [Status Cards](#status-cards)):

```
docs/vault/Proposals/
└── feature-name-proposal/
    ├── description.md        # Required. Entry point for the proposal.
    ├── plan.md               # AI implementation plan (required before the draft can be approved)
    ├── decisions.md          # Optional. Decisions and research notes.
    ├── open-questions.md     # Optional. Registry of open design questions.
    ├── notes.md              # Optional. Observations that fit nowhere else.
    ├── audits/               # Optional. Timestamped adversarial reviews of the proposal docs.
    ├── reviews/              # Optional. Timestamped reviews of the implementation.
    ├── specs/
    │   ├── requirements.md   # or specs/requirements/* if the domain is large
    │   └── architecture.md   # or specs/architecture/* if the domain is large
    └── resources/            # Optional. Supporting files (diagrams, images, etc.)
```

Prefer a single `specs/requirements.md` / `specs/architecture.md` over a `specs/<kind>/*`
directory unless the domain genuinely splits into multiple documents.

### File Responsibilities

| File | Required | Purpose |
|------|----------|---------|
| `description.md` | Yes | Title, frontmatter, a `## Brief` (see [Brief](#brief)), general description, underlying reasons/context, links to **all** other artifacts in the proposal, and links to related proposals. The entry point for both humans and AI agents. |
| `plan.md` | Before draft approval | The AI agent implementation plan: step-by-step execution plan, testing strategy, migration and rollback path. |
| `decisions.md` | No | Decisions made (by the AI agent or the developer) and research relevant to the implementation or requirements definition. |
| `open-questions.md` | No | Registry of open design questions. One entry per question, each with a status: `open`, `resolved`, or `dismissed` (out of scope, with rationale); a question without one of these markers counts as open. Every entry is self-contained per [Self-Containment](#self-containment) — a reader can understand and decide it from the entry alone. When a question resolves, the answer lands in the document it belongs to (`specs/`, `plan.md`, or `decisions.md`) and the entry records a one-line outcome plus a link to it. Questions may be registered by anyone (developer or AI agent) at any time; audits that surface a question rather than a defect register it here. |
| `notes.md` | No | Noteworthy comments and observations that do not fit the other documents but may be useful to the developer. |
| `audits/*` | No | Timestamped adversarial reviews/audits of the proposal documents (the specs, plan, and description — **not** the implementation), written by an AI agent or a developer. One file per audit, named `YYYY-MM-DD-<author-or-slug>.md`. Each issue raised in an audit MUST carry an explicit resolution status: `resolved`, `debunked`, or `irrelevant`; an issue without one of these markers counts as unresolved. |
| `reviews/*` | No | Timestamped reviews of the **implementation** (the code a proposal produced, checked against its documents), named `YYYY-MM-DD-<author-or-slug>.md`. Each finding carries a status (`open`, `resolved`, `debunked`, `irrelevant`); a finding without one counts as open. A review that requires design changes is the usual trigger for a revision (see [Revisions](#revisions)). |
| `specs/requirements.md` (or `specs/requirements/*`) | Before draft approval | User stories and requirements, including acceptance criteria (definition of done). |
| `specs/architecture.md` (or `specs/architecture/*`) | No | Technical architecture: diagrams, definitions, and technical decisions. |
| `resources/*` | No | Files useful for the implementation (binaries, images, etc.). Avoid committing large binaries to git. |

### Self-Containment

Every proposal document — and every `open-questions.md` entry in particular —
stands alone: a reader holding the proposal directory and nothing else can understand it without opening the code, the sibling proposals, or an earlier conversation. The rules:

- **Anchor to the code.** A question or decision about behavior names its file and
  function (`billing/invoice.py`, `Invoice.finalize`) — never a generic noun standing
  in for a code site ("the merge", "the handler", "the runner" where a `JobRunner`
  class exists).
- **Define terms of art at first use inside the document or entry** — a parenthetical, a
  one-line definition, or a `(D*n*)` citation accompanied by enough inline context that
  the sentence follows without leaving the file. A term borrowed from another proposal
  gets its definition, not just its citation; a lexicon row in `specs/architecture.md` does
  not exempt other documents from giving the term its inline context.
- **Qualify a shared term with its domain.** Two domains may use the same term (the
  order status and the payment status) as long as each use makes its domain clear. In
  prose, always write the domain with the term ("the payment status", never a bare
  "the status" where both exist). Don't propose a rename only because a word is used
  elsewhere, since a unique name per domain is impossible. Do object when a name
  misstates its own scope: a prefix must cover everything the concept spans. In code, a
  short name (a `status` argument) is fine where its context fixes the domain. A member
  is qualified by its owner: a method or attribute of a class (`Order.status`), or a key
  nested under its parent object, takes its domain from that parent. Two such members
  of different owners never clash, and are never renamed apart.
- **State the impact of each answer** to an open question: what changes, where, and what
  each alternative costs. An entry a reader cannot decide from its own text is a
  placeholder, not a question.
- **Prefer concrete instances over abstract categories**: "an order whose payment is
  captured twice", not "a duplicate-side-effect case".

The historical single-document structure (Context, Options Analysis, Recommended Solution,
Implementation Plan, Testing Strategy, Migration Path) maps onto the new files as follows:
Context and Recommended Solution go into `description.md`; Options Analysis goes into
`description.md` or `decisions.md`; Implementation Plan, Testing Strategy, and Migration
Path go into `plan.md`.

## Brief

`description.md` opens with a `## Brief` section, directly under the title: **one
paragraph** of plain prose that says broadly what the proposal intends and why, so a
developer gets the intent at a glance. It names the problem, the direction of the change
and its goal; it carries no decisions list, status, or links that the reader must follow
to understand it. Tooling reads it from this section (the vault's Home dashboard shows it
on the proposal's card), so keep the heading exact and the text a single paragraph. A
proposal without the section has an empty brief: nothing is shown for it. Update the
brief when a revision changes the intent.

## Frontmatter

Every Markdown document in a proposal starts with YAML frontmatter, so Obsidian shows its
fields as properties and agents can filter the design history by them:

| Field | Value | In |
|-------|-------|----|
| `type` | by file: `proposal` (`description.md`), `proposal-plan`, `proposal-decisions`, `proposal-open-questions`, `proposal-notes`, `proposal-requirements`, `proposal-architecture`, `proposal-spec` (other `specs/*`), `proposal-audit` (`audits/*`), `proposal-review` (`reviews/*`), `proposal-resource` (`resources/*`), `proposal-other` (anything else) | every document |
| `date` | the date the document was created (`YYYY-MM-DD`) | every document |
| `tags` | `[proposal]`, plus any topic tags | every document |
| `ai-first` | `true` | every document |
| `proposal` | `"[[Proposals/<name>/description\|<name>]]"`, the proposal's entry point | every document but `description.md` |
| `status` | `"[[<name>]]"`, a link to the proposal's status card; never a status value | `description.md` |
| `author` | creator of the proposal: name, username or `@mention` | `description.md` |
| `related` | related proposals as `"[[Proposals/<name>/description\|<name>]]"`, issues, tickets or PRs | `description.md`, optional |

`related-notes` (optional, `description.md`) holds prose about the related items when a
list is not enough. Older documents may carry further keys (`created`, `target`, `phase`,
...); they are kept.

### Example `description.md`

```markdown
---
type: proposal
date: 2026-11-05
tags: [proposal]
ai-first: true
status: "[[feature-name-proposal]]"
author: "@username"
related: ["[[Proposals/other-proposal/description|other-proposal]]", "#12"]
---
# Proposal Title

## Context
...
```

## No Secrets

The proposals and the status cards are pushed with the repository, like every
shared vault path. None of them may hold a secret: credentials, tokens, API keys,
passwords, private keys, connection strings with credentials, private hostnames or
addresses, or personal data. Name where the secret lives instead ("the token in the skill's
`.env`"). If one slipped in: stop and tell the developer the file and, if committed, the
commit; remove it if uncommitted; if committed but not pushed, rewrite the local history so
no commit holds it, only after the developer agrees; if pushed, the developer decides.
Never rotate a secret unless the developer explicitly asks.

## Statuses and Status Cards

### Status Cards

Each proposal has exactly one status card, `docs/vault/Boards/Proposals_tasks/<name>.md`, a
task of the dotpm Obsidian plugin's project `docs/vault/Boards/Proposals.md` (the Proposal
Status board). The card holds the only copy of the proposal's status and priority:

```yaml
---
pm-task: true
projectId: "[[Proposals|Proposals]]"
parentId:
id: "feature-name-proposal"
title: "feature-name-proposal"
type: "task"
status: "draft"
priority: "high"
---

[proposal](../../Proposals/feature-name-proposal/description.md)
```

| `status` | Status |
|---|---|
| `draft` | Draft |
| `approved` | Approved |
| `pending-review` | Pending Review |
| `implemented` | Implemented |
| `rejected` | Rejected |

The file name, `id` and `title` equal the proposal's directory name. dotpm owns the card:
it rewrites the frontmatter and may rename the file after its title when the card is moved
on the board, so the card carries nothing but the status, the priority and the link. A new
card is also listed in the project's `taskIds`. List every status with
`grep -H '^status:' docs/vault/Boards/Proposals_tasks/*.md`;
`python3 scripts/check_proposals.py` checks that proposals and cards stay paired (CI runs
it on every push).

### Priority Values

- **`critical`**: Must be addressed immediately (security vulnerabilities, production outages)
- **`high`**: Important, should be addressed in the next sprint/cycle
- **`medium`**: Normal priority, schedule as capacity allows
- **`low`**: Nice to have, backlog item

### Status Definitions

- **Draft**: Requirements and specs are being defined (by the developer or the AI agent).
  `plan.md` does not exist yet or is incomplete. The proposal is not approved for
  implementation. A proposal under revision (see [Revisions](#revisions)) is also a
  Draft: its `plan.md` holds the implemented revision's phases plus the new revision's
  phases.
- **Approved**: The developer has explicitly approved the complete draft (specs and
  `plan.md`). The AI agent may now implement the solution.
- **Pending Review**: The AI agent has finished coding the solution. The implementation
  is awaiting the developer's review.
- **Rejected**: Declined, with reasoning documented.
- **Implemented**: The developer has reviewed and approved the implementation.

### Status Transitions

- **Draft → Approved**: Only via explicit developer approval of the complete draft
  (including the final implementation plan). Never self-approve. **Hard audit gate**: if
  any audit in `audits/` has issues not marked as resolved, debunked, or irrelevant, the
  proposal MUST NOT move to `Approved` — even when explicitly prompted by the user.
  **Hard open-questions gate**: any question in `open-questions.md` not marked `resolved`
  or `dismissed` blocks the transition the same way.
- **Approved → Pending Review**: Automatically moved by the AI agent after it finishes
  coding the solution.
- **Pending Review → Implemented**: Only via explicit developer review approval of the
  implementation. Never self-implement-status.
- **Pending Review → Draft (revision)**: When the developer's review of the
  implementation requires design changes. Only on the developer's explicit decision.
  The implementation stays in the codebase as the revision's baseline; nothing is
  reverted. See [Revisions](#revisions).
- **Draft or Approved → Rejected**: Any time the developer declines the proposal.

When a proposal's status changes: set the `status` of its card (or move the card on the
Proposals board). Nothing else moves: the directory, its links and `description.md`
stay as they are.

### Tags

Two transitions are tagged in git, so that each approved design and each accepted
implementation can be recovered exactly. `<name>` is the proposal's directory name.

| Transition | Tag | Points at |
|---|---|---|
| Draft → Approved (first draft) | `<name>/r1` | the commit holding the approved draft |
| Draft → Approved (after a revision) | `<name>/r2`, `<name>/r3`, … | the commit holding the approved revision |
| Pending Review → Implemented | `<name>/implemented` | the commit setting the proposal's card to `implemented` |

Every tag carries a suffix: git cannot hold a tag `<name>` beside a tag `<name>/r2`.
The documents must be committed before the transition so the tag has a commit to
point at.

## Revisions

A revision reworks a proposal whose implementation already exists (the **Pending
Review → Draft (revision)** transition). The implementation is the revision's
starting point, so each document takes the viewpoint its reader needs:

- **`decisions.md` and `specs/`** describe the **target state**, as if written fresh.
  An implementing agent needs one unambiguous goal, not a narrative.
- **Each changed decision carries an amendment note**: one line naming the date, the
  source (for example a review finding), and what it previously said. A superseded
  decision is marked superseded and kept, never deleted.
- **`plan.md`** keeps the earlier revisions' phases, marked with the commit that
  implemented them, and gains a new revision section. That section opens with its
  **baseline commit**: the code the revision starts from. Every phase in it is a change
  from that baseline. What stands unchanged is listed as kept, so it is not rebuilt.
  Nothing is reset.
- **`description.md`** gains a **Revisions** section: each revision, its approval
  commit or tag, its implementing commit, and the review that triggered the next one.
- **The triggering review stays in `reviews/`** unchanged in substance. It is the
  record linking the implemented revision to the next one. Each of its findings points
  to where the revision carries it.
- **The audit and open-questions gates apply to the revision** like any draft. A new
  audit of the revision belongs in `audits/` before it is approved.

## Cross-References

- Reference other proposals by linking their entry point:
  `../other-proposal/description.md` (from within another proposal directory).
- Never deep-link from one proposal to another proposal's `plan.md`, `specs/*`, or other
  internal files — those paths are the least stable.
- In plain text, the directory name (e.g. `other-proposal`) is the canonical identifier
  for a proposal.

## Code Notes

Inline code comments serve the reader of the code as it stands — they are not a vehicle
for narrating a change. A note relative to a specific code change may land inline **only
when it is short and primordial for a developer to be aware of** (a hazard, an invariant,
a non-obvious constraint the code cannot express). Any general explanation behind a code
change — the rationale, the alternatives considered, the reasoning that produced the diff
— belongs in the associated proposal's `notes.md`, never in the code.

## AI Agent Workflow

If you are an AI agent creating or working on proposals, you MUST follow this workflow:

1. **Create the proposal skeleton**: directory `docs/vault/Proposals/kebab-name/`
   containing `description.md` (frontmatter, title, a `## Brief`, general description,
   underlying reasons), and its status card `docs/vault/Boards/Proposals_tasks/kebab-name.md` with
   `status: "draft"` unless explicitly instructed otherwise, listed in the `taskIds` of
   `docs/vault/Boards/Proposals.md`. Use placeholder values (e.g. `TBD`) for unknown
   information. For security-related proposals, default the card's `priority` to
   `critical` or `high`. Fill `related` if the developer mentions specific tickets, PRs,
   or other proposals.
2. **Always ask the developer** whether the AI agent should generate the specifications,
   or whether the developer wants to define them themselves. Never assume either path.
3. **If the developer defines the specs themselves**: ask them whether they want the AI agent
   to do some research first and suggest potential approaches (recorded in
   `decisions.md`); if so, do that research and record it before they start. Then generate
   the directory structure, `description.md`, `notes.md`, and any other documents the
   developer asks for; then tell the developer that the baseline documentation has been
   generated and to say when the specs are done. When the developer says the specs are
   done, go through a review
   process: validate the design against the requirements and the codebase, and bring up
   any issues found, recording the review outcome in `decisions.md` (accepted changes and
   rationale) and `notes.md` (open observations).
4. **If the AI agent generates the specs**: draft the specs and remaining documents, then
   perform the same review and validation pass on your own work before presenting the
   proposal to the developer.
5. **If blockers are found during review**: keep the status at `Draft`, report the issues,
   and wait for the developer. **If no blockers are found**: generate the remaining
   proposal documents, including `plan.md`, and present the complete draft to the
   developer for approval.
6. **Never move a proposal forward from Draft status unless the developer has explicitly
   approved the draft** (specs and final implementation plan). The AI agent never sets
   `Approved` itself. **Audit gate: before setting `Approved` (even when explicitly
   prompted by the user), check every file in `audits/` — if any audit has issues not
   marked as resolved, debunked, or irrelevant, the transition is forbidden.** The
   developer resolves audit issues by updating the audit file itself (marking each issue
   resolved, debunked, or irrelevant with rationale), not by overriding the gate in chat.
   **Open-questions gate: check `open-questions.md` the same way — any question not
   marked `resolved` or `dismissed` forbids the transition.**
7. **Never begin implementing a proposal that is not in `Approved` status.** This rule has
   no exceptions.
8. After finishing coding the solution, **automatically move the proposal to
   `Pending Review`** (set the card's `status` to `pending-review`) and ask the developer to review the
   implementation. The AI agent
   never sets `Implemented` itself — `Pending Review → Implemented` requires explicit
   developer review approval.
