#!/usr/bin/env python3
"""Check that proposals and their dotpm status cards stay paired.

Each proposal under ``docs/vault/Proposals/<name>/`` has exactly one status card,
``docs/vault/Boards/Proposals_tasks/<name>.md``, which holds the only copy of the
proposal's status and priority (rules: ``docs/vault/Proposals/AGENTS.md``). This
script checks the pairing, the card fields, and the frontmatter every proposal
document carries. It reads files only and needs nothing but the standard library.

    python3 scripts/check_proposals.py [VAULT]     exit 1 and list every problem
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_VAULT = ROOT / 'docs' / 'vault'

STATUSES = {'draft', 'approved', 'pending-review', 'implemented', 'rejected'}
PRIORITIES = {'critical', 'high', 'medium', 'low'}
FRONTMATTER = re.compile(r'\A---\n(.*?)\n---\n', re.S)
ROOT_TYPES = {
    'description.md': 'proposal',
    'plan.md': 'proposal-plan',
    'decisions.md': 'proposal-decisions',
    'open-questions.md': 'proposal-open-questions',
    'notes.md': 'proposal-notes',
}
SPEC_TYPES = {'requirements.md': 'proposal-requirements', 'architecture.md': 'proposal-architecture'}
DIR_TYPES = {'audits': 'proposal-audit', 'reviews': 'proposal-review', 'resources': 'proposal-resource'}


def frontmatter(path: Path) -> dict[str, str] | None:
    """The flat ``key: value`` pairs of a file's YAML frontmatter (quotes stripped)."""
    match = FRONTMATTER.match(path.read_text(encoding='utf-8'))
    if match is None:
        return None
    fields = {}
    for line in match.group(1).splitlines():
        key, sep, value = line.partition(':')
        if sep and key and not key.startswith((' ', '-')):
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in '"\'':
                value = value[1:-1]
            fields[key.strip()] = value
    return fields


def expected_type(relative: Path) -> str:
    parts = relative.parts
    if len(parts) == 1:
        return ROOT_TYPES.get(parts[0], 'proposal-other')
    if parts[0] == 'specs':
        return SPEC_TYPES.get(parts[1], 'proposal-spec') if len(parts) == 2 else 'proposal-spec'
    return DIR_TYPES.get(parts[0], 'proposal-other')


def links_proposal(card: Path, name: str) -> bool:
    return f'](../../Proposals/{name}/description.md)' in card.read_text(encoding='utf-8')


def problems(vault: Path) -> list[str]:
    """Every pairing or frontmatter defect in ``vault``; empty when consistent."""
    found: list[str] = []
    proposals_dir = vault / 'Proposals'
    cards_dir = vault / 'Boards' / 'Proposals_tasks'
    proposals = sorted(p.name for p in proposals_dir.iterdir() if p.is_dir()) if proposals_dir.is_dir() else []
    cards = {p.stem: p for p in cards_dir.glob('*.md')} if cards_dir.is_dir() else {}

    for name in sorted(set(proposals) - set(cards)):
        found.append(f'{name}: no status card in Boards/Proposals_tasks/')
    for stem, card in sorted(cards.items()):
        fields = frontmatter(card) or {}
        if stem not in proposals:
            found.append(f'{card.name}: card for no proposal')
        if fields.get('id') != stem or fields.get('title') != stem:
            found.append(f'{card.name}: id and title must equal the file name {stem!r}')
        if fields.get('status') not in STATUSES:
            found.append(f'{card.name}: status {fields.get("status")!r} is not one of {sorted(STATUSES)}')
        if fields.get('priority', '') not in PRIORITIES | {''}:
            found.append(f'{card.name}: priority {fields.get("priority")!r} is not one of {sorted(PRIORITIES)}')
        if not links_proposal(card, stem):
            found.append(f'{card.name}: body does not link ../../Proposals/{stem}/description.md')
    # A second card for one proposal: another card whose link names it.
    for name in proposals:
        owners = sorted(stem for stem, card in cards.items() if links_proposal(card, name))
        if len(owners) > 1:
            found.append(f'{name}: {len(owners)} cards link it ({", ".join(owners)})')

    for name in proposals:
        folder = proposals_dir / name
        description = folder / 'description.md'
        if not description.is_file():
            found.append(f'{name}: no description.md')
        for document in sorted(folder.rglob('*.md')):
            relative = document.relative_to(folder)
            label = f'{name}/{relative.as_posix()}'
            fields = frontmatter(document)
            if fields is None:
                found.append(f'{label}: no frontmatter')
                continue
            for key in ('type', 'date', 'tags', 'ai-first'):
                if key not in fields:
                    found.append(f'{label}: frontmatter lacks {key!r}')
            if fields.get('type') != expected_type(relative):
                found.append(f'{label}: type {fields.get("type")!r}, expected {expected_type(relative)!r}')
            if document == description:
                if fields.get('status') != f'[[{name}]]':
                    found.append(f'{label}: status must link the card as "[[{name}]]"')
                if 'priority' in fields:
                    found.append(f'{label}: priority belongs on the card')
            elif fields.get('proposal') != f'[[Proposals/{name}/description|{name}]]':
                found.append(f'{label}: proposal must be "[[Proposals/{name}/description|{name}]]"')
    return found


def main(argv: list[str]) -> int:
    vault = Path(argv[1]) if len(argv) > 1 else DEFAULT_VAULT
    found = problems(vault)
    for problem in found:
        print(problem)
    if found:
        print(f'{len(found)} problem(s); rules in docs/vault/Proposals/AGENTS.md', file=sys.stderr)
        return 1
    print('proposals and status cards are consistent')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
