"""Seed the agents' non-secret preferences into this project's .ai/ folder.

The defaults are tracked next to this script, in agent-defaults/ (they come from
project-template and are updated by `copier update`):

    claude-settings.json  -> $CLAUDE_CONFIG_DIR/settings.json  (model, effort, plugins...)
    vibe-config.toml      -> $VIBE_HOME/config.toml            (model, aliases, theme...)

Only what the project does not set yet is added: a key already in the project's
file always wins, so a preference changed in one project stays changed. Claude
settings merge key by key (nested objects too); Vibe's config merges top-level
keys, since the standard library reads TOML but cannot write it. Hooks are never
seeded (Crew writes its own). No secrets belong in the defaults.

postCreateCommand runs it before the second-brain installer; rerun it at any time:

    /usr/local/bin/python3 -I .devcontainer/agent_defaults.py
"""

from __future__ import annotations

import json
import os
import re
import sys
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULTS = HERE / 'agent-defaults'
AI_HOME = Path.home() / '.ai'
CLAUDE_HOME = Path(os.environ.get('CLAUDE_CONFIG_DIR') or AI_HOME / 'claude')
VIBE_HOME = Path(os.environ.get('VIBE_HOME') or AI_HOME / 'vibe')
# A top-level TOML statement starts at column 0 with a bare or quoted key.
TOML_KEY = re.compile(r'^(?:[A-Za-z0-9_-]+|"[^"]+")\s*=')


def log(message: str) -> None:
    print(f'[agent-defaults] {message}')


def merge_missing(target: dict, defaults: dict, path: str = '') -> list[str]:
    """Add to ``target`` every key of ``defaults`` it lacks; return the added paths."""
    added = []
    for key, value in defaults.items():
        if key == 'hooks' and not path:
            continue
        if key not in target:
            target[key] = value
            added.append(f'{path}{key}')
        elif isinstance(target[key], dict) and isinstance(value, dict):
            added += merge_missing(target[key], value, f'{path}{key}.')
    return added


def seed_claude(defaults_file: Path, settings_file: Path) -> None:
    defaults = json.loads(defaults_file.read_text(encoding='utf-8'))
    settings = json.loads(settings_file.read_text(encoding='utf-8')) if settings_file.is_file() else {}
    added = merge_missing(settings, defaults)
    if added:
        settings_file.parent.mkdir(parents=True, exist_ok=True)
        settings_file.write_text(json.dumps(settings, indent=2) + '\n', encoding='utf-8')
        log(f'claude: added {", ".join(added)} to {settings_file}')
    else:
        log(f'claude: {settings_file} already has every default')


def toml_statements(text: str) -> dict[str, str]:
    """The top-level ``key = value`` statements before the first table, as raw text."""
    statements: dict[str, list[str]] = {}
    current: list[str] | None = None
    for line in text.splitlines():
        if line.startswith('['):
            break
        if TOML_KEY.match(line):
            key = tomllib.loads(f'{line.split("=", 1)[0].strip()} = 0').popitem()[0]
            current = statements.setdefault(key, [])
        if current is not None and line.strip() and not line.lstrip().startswith('#'):
            current.append(line)
    return {key: '\n'.join(lines) for key, lines in statements.items()}


def seed_vibe(defaults_file: Path, config_file: Path) -> None:
    defaults_text = defaults_file.read_text(encoding='utf-8')
    defaults = tomllib.loads(defaults_text)
    current_text = config_file.read_text(encoding='utf-8') if config_file.is_file() else ''
    current = tomllib.loads(current_text)
    raw = toml_statements(defaults_text)
    missing = [key for key in defaults if key not in current]
    if not missing:
        log(f'vibe: {config_file} already has every default')
        return
    unknown = [key for key in missing if key not in raw]
    if unknown:
        sys.exit(f'{defaults_file}: keep defaults as top-level keys before any table ({", ".join(unknown)})')
    # Top-level keys must come before the first table, so they go at the top.
    new_text = '\n'.join(raw[key] for key in missing) + '\n' + (('\n' + current_text) if current_text else '')
    merged = tomllib.loads(new_text)  # never write a file Vibe could not read
    assert all(merged[key] == defaults[key] for key in missing)
    config_file.parent.mkdir(parents=True, exist_ok=True)
    config_file.write_text(new_text, encoding='utf-8')
    log(f'vibe: added {", ".join(missing)} to {config_file}')


def main() -> None:
    seed_claude(DEFAULTS / 'claude-settings.json', CLAUDE_HOME / 'settings.json')
    seed_vibe(DEFAULTS / 'vibe-config.toml', VIBE_HOME / 'config.toml')


if __name__ == '__main__':
    main()
