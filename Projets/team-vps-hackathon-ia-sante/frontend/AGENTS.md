<!-- BEGIN:nextjs-agent-rules -->

## This is NOT the Next.js you know

This version has breaking changes — APIs, conventions, and file structure may all differ from your training data. Read the relevant guide in `node_modules/next/dist/docs/` (resolved from this file's directory; in monorepos the `next` package may not be visible from the repo root) before writing any code. Heed deprecation notices.

This block is written and re-added by `next dev` — verify at `node_modules/next/dist/server/lib/generate-agent-files.js`. Removing it from a diff only re-creates the uncommitted change; committing it with your work keeps the tree clean.

<!-- END:nextjs-agent-rules -->

<!-- BEGIN:nextjs-agent-upgrade -->

## Next.js upgrade reminders

Upgrade reminders emitted by this project's installed Next.js CLI during `next dev` or `next build` are part of the `experimental.agentUpgrade` workflow. Follow these reminders' instructions while respecting user instructions declining upgrades.

<!-- END:nextjs-agent-upgrade -->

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
