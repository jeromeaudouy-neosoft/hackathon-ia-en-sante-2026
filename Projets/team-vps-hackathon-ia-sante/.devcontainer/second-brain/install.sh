#!/usr/bin/env bash
# =============================================================================
# obsidian-second-brain: install / update for this dev container
# =============================================================================
# Installs the obsidian-second-brain skill (github.com/eugeniughelbur/
# obsidian-second-brain) at the commit pinned in `ref`, with the local patches in
# `patches/`, for Claude Code and Mistral Vibe. Idempotent: postCreateCommand
# runs it in every new container, and you can rerun it at any time.
#
#   install.sh                 ensure everything is installed at `ref`
#   install.sh --update [ref]  move to <ref> (default: the project's default
#                              branch head), re-apply the patches, record the
#                              new commit in `ref`
#   install.sh --status        show the clone's version and patch state
#   install.sh --save-patch N  save the clone's edits (beyond the other patches)
#                              as patches/N.patch (saves only; run install.sh after)
#
# Tracked, next to this script (they come from project-template and are
# updated by `copier update`; a change here is an ordinary commit):
#   ref                      the pinned obsidian-second-brain commit
#   patches/*.patch          local changes, applied in name order
#
# Per-developer state, in the per-project ~/.ai bind mount (survives rebuilds):
#   ~/.ai/common/obsidian-second-brain/
#     repo/                  the obsidian-second-brain clone
#     .env                   skill config and API keys (OBSIDIAN_ENV_FILE)
#     .patches-applied/      exact copies of what is applied now
#     crew-setup.log         output of the last Crew setup
#
# Working on a patch:
#   1. edit files in repo/ directly; runs keep your edits and build with them
#   2. install.sh --save-patch <name>        records them as patches/<name>.patch
#   3. edit more, --save-patch <name> again  updates that patch
#   --update refuses while repo/ has edits not saved in a patch. A patch the
#   obsidian-second-brain project has since merged is reported as obsolete and
#   skipped; one that no longer applies is retried as a 3-way merge, and a
#   conflict stops the run. To share a patch with other projects, copy it into
#   project-template's template/.devcontainer/second-brain/patches/.
#
# Environment (set in .devcontainer/devcontainer.json remoteEnv):
#   CLAUDE_CONFIG_DIR     Claude Code home              (default ~/.ai/claude)
#   VIBE_HOME             Mistral Vibe home             (default ~/.ai/vibe)
#   OBSIDIAN_VAULT_PATH   vault location                (default <workspace>/docs/vault)
#   OBSIDIAN_ENV_FILE     skill config file             (default <state>/.env)
#   OSB_WORKSPACE         project receiving .agents/skills (default: git root of $PWD)
#   OSB_STATE_DIR         state directory               (default ~/.ai/common/obsidian-second-brain)
#   OSB_VAULT_OWNER, OSB_VAULT_PRESET, OSB_VAULT_STYLE   vault bootstrap settings
#   OSB_CREW_AGENTS       Crew agents ("claude vibe"; "none" disables Crew)
# Settings are recorded in .env (environment wins) so they stay visible.
# =============================================================================
set -euo pipefail

UPSTREAM="https://github.com/eugeniughelbur/obsidian-second-brain.git"
SKILL="obsidian-second-brain"
MANIFEST_NAME=".obsidian-second-brain.manifest"
BOOTSTRAP_MARKER=".osb-bootstrapped"
# Files the vault bootstrap creates that this project does not use.
BOOTSTRAP_SKIP=("Boards/Engineering.md")

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REF_FILE="$HERE/ref"
PATCHES="$HERE/patches"
AI_HOME="$HOME/.ai"
STATE="${OSB_STATE_DIR:-$AI_HOME/common/$SKILL}"
REPO="$STATE/repo"
APPLIED="$STATE/.patches-applied"
CLAUDE_HOME="${CLAUDE_CONFIG_DIR:-$AI_HOME/claude}"
VIBE_DIR="${VIBE_HOME:-$AI_HOME/vibe}"
ENV_FILE="${OBSIDIAN_ENV_FILE:-$STATE/.env}"

log()  { printf '[second-brain] %s\n' "$*"; }
warn() { printf '[second-brain] WARNING: %s\n' "$*" >&2; }
die()  { printf '[second-brain] ERROR: %s\n' "$*" >&2; exit 1; }

UPDATE=0
UPDATE_REF=""
MODE=install
case "${1:-}" in
  "") ;;
  --update) UPDATE=1; UPDATE_REF="${2:-}" ;;
  --status) MODE=status ;;
  --save-patch)
    MODE=save
    SAVE_NAME="${2:-}"
    [[ "$SAVE_NAME" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]] || die "--save-patch needs a name (letters, digits, . _ -)"
    SAVE_NAME="${SAVE_NAME%.patch}"
    ;;
  -h|--help) awk 'NR > 1 && /^#/ { print; next } NR > 1 { exit }' "${BASH_SOURCE[0]}"; exit 0 ;;
  *) die "unknown argument: $1 (see --help)" ;;
esac

WORKSPACE="${OSB_WORKSPACE:-$(git -C "$HERE" rev-parse --show-toplevel 2>/dev/null || true)}"
[[ -n "$WORKSPACE" && -d "$WORKSPACE" ]] || die "set OSB_WORKSPACE (no git root found from $HERE)"
VAULT="${OBSIDIAN_VAULT_PATH:-$WORKSPACE/docs/vault}"
[[ -s "$REF_FILE" ]] || die "$REF_FILE is missing or empty"
PINNED="$(tr -d '[:space:]' < "$REF_FILE")"

# ── 1. The obsidian-second-brain clone ──────────────────────────────────────
mkdir -p "$STATE"
if [[ ! -d "$REPO/.git" ]]; then
  log "cloning $UPSTREAM"
  git clone --quiet "$UPSTREAM" "$REPO"
fi

# ── Patches ──────────────────────────────────────────────────────────────────
# State is judged by tree ids, never by `git status`: the working tree (tracked
# + untracked, .gitignore honoured) is compared with HEAD plus the applied
# copies, built in a throwaway index so neither repo/'s index nor files move.
g() { git -C "$REPO" "$@"; }

list_patches() {  # list_patches DIR: *.patch in name order
  local f
  for f in "$1"/*.patch; do [[ -f "$f" ]] && printf '%s\n' "$f"; done
  return 0
}

tree_with() {  # tree_with PATCH...: tree id of HEAD with the patches applied
  local tmp p rc=0
  tmp="$(mktemp -d)"
  GIT_INDEX_FILE="$tmp/index" g read-tree HEAD
  for p in "$@"; do
    GIT_INDEX_FILE="$tmp/index" g apply --cached --whitespace=nowarn "$p" 2>/dev/null || { rc=1; break; }
  done
  (( rc )) || GIT_INDEX_FILE="$tmp/index" g write-tree
  rm -rf "$tmp"
  return "$rc"
}

worktree_tree() {  # tree id of the working tree as it is on disk
  local tmp
  tmp="$(mktemp -d)"
  GIT_INDEX_FILE="$tmp/index" g read-tree HEAD
  GIT_INDEX_FILE="$tmp/index" g add -A
  GIT_INDEX_FILE="$tmp/index" g write-tree
  rm -rf "$tmp"
}

repo_state() {  # clean | patched (exactly the applied copies) | edited
  local actual expected applied=()
  actual="$(worktree_tree)"
  if [[ "$actual" == "$(g rev-parse 'HEAD^{tree}')" ]]; then echo clean; return; fi
  mapfile -t applied < <(list_patches "$APPLIED")
  if (( ${#applied[@]} )) && expected="$(tree_with "${applied[@]}")" && [[ "$actual" == "$expected" ]]; then
    echo patched
  else
    echo edited
  fi
}

patches_in_sync() {  # are the applied copies identical to patches/?
  local cur=() app=() i
  mapfile -t cur < <(list_patches "$PATCHES")
  mapfile -t app < <(list_patches "$APPLIED")
  (( ${#cur[@]} == ${#app[@]} )) || return 1
  for i in "${!cur[@]}"; do
    [[ "$(basename "${cur[$i]}")" == "$(basename "${app[$i]}")" ]] || return 1
    cmp -s "${cur[$i]}" "${app[$i]}" || return 1
  done
}

unapply_patches() {  # reverse the applied copies, newest first
  local app=() i
  mapfile -t app < <(list_patches "$APPLIED")
  for (( i = ${#app[@]} - 1; i >= 0; i-- )); do
    g apply -R --whitespace=nowarn "${app[$i]}"
    rm "${app[$i]}"
  done
}

apply_patches() {  # apply patches/ in order; record each in .patches-applied/
  local cur=() p name n=0
  mapfile -t cur < <(list_patches "$PATCHES")
  mkdir -p "$APPLIED"
  for p in "${cur[@]}"; do
    name="$(basename "$p")"
    if g apply --check --whitespace=nowarn "$p" 2>/dev/null; then
      g apply --whitespace=nowarn "$p"
    elif g apply -R --check --whitespace=nowarn "$p" 2>/dev/null; then
      warn "patch $name is already in obsidian-second-brain $(g describe --tags --always); delete patches/$name"
      continue
    elif g apply --3way --whitespace=nowarn "$p" >/dev/null 2>&1; then
      g reset -q
      log "patches: $name applied with a 3-way merge; re-save it with --save-patch ${name%.patch}"
    else
      die "patch $name conflicts with $(g describe --tags --always): resolve the conflicts in $REPO, then run --save-patch ${name%.patch}"
    fi
    cp "$p" "$APPLIED/$name"
    n=$((n + 1))
  done
  (( n == 0 )) || log "patches: $n applied"
}

sync_patches() {  # make repo/ = HEAD + patches/, unless it carries unsaved edits
  local state
  state="$(repo_state)"
  case "$state" in
    clean) rm -rf "$APPLIED" ;;
    edited)
      warn "repo/ has edits not saved in patches/ (patch work in progress?); building with them as is."
      warn "save them with: install.sh --save-patch <name>"
      return 0 ;;
  esac
  if [[ "$state" == patched ]] && patches_in_sync; then
    log "patches: $(list_patches "$APPLIED" | wc -l) applied, unchanged"
    return 0
  fi
  unapply_patches
  apply_patches
}

checkout_clean() {  # checkout_clean TARGET: move repo/ to TARGET with the patches taken off
  case "$(repo_state)" in
    edited) return 1 ;;
    clean) rm -rf "$APPLIED" ;;
    patched) unapply_patches ;;
  esac
  g reset -q
  if ! g cat-file -e "$1^{commit}" 2>/dev/null; then
    g fetch --quiet --tags origin
  fi
  g checkout --quiet --detach "$1"
}

if [[ "$MODE" == status ]]; then
  state="$(repo_state)"
  echo "repo/:   $(g describe --tags --always) ($(g rev-parse --short HEAD)), pinned ${PINNED:0:7}"
  echo "state:   $state"
  echo "patches: $(list_patches "$PATCHES" | xargs -r -n1 basename | tr '\n' ' ')"
  echo "applied: $(list_patches "$APPLIED" | xargs -r -n1 basename | tr '\n' ' ')"
  patches_in_sync || echo "         (patches/ differs from what is applied; the next run re-applies)"
  [[ "$(g rev-parse HEAD)" == "$PINNED"* ]] || echo "         (repo/ is not at the pinned ref; the next run moves it)"
  if [[ "$state" == edited ]]; then
    mapfile -t applied < <(list_patches "$APPLIED")
    base="$(tree_with "${applied[@]}")" || base="$(g rev-parse 'HEAD^{tree}')"
    echo "unsaved edits:"
    g diff --stat "$base" "$(worktree_tree)"
  fi
  exit 0
fi

if [[ "$MODE" == save ]]; then
  [[ "$(repo_state)" != clean ]] || die "repo/ has no edits to save"
  g reset -q  # drop conflict entries a 3-way apply leaves in the index; files untouched
  mkdir -p "$PATCHES" "$APPLIED"
  out="$PATCHES/$SAVE_NAME.patch"
  others=()
  while IFS= read -r p; do
    [[ "$(basename "$p")" == "$SAVE_NAME.patch" ]] || others+=("$p")
  done < <(list_patches "$APPLIED")
  base="$(tree_with "${others[@]}")" || die "the other applied patches no longer apply to HEAD"
  actual="$(worktree_tree)"
  [[ "$base" != "$actual" ]] || die "repo/ has no edits beyond the other patches"
  {
    printf 'Local patch %s for %s, saved %s by install.sh --save-patch.\n\n' \
      "$SAVE_NAME" "$(g describe --tags --always)" "$(date -u +%Y-%m-%dT%H:%MZ)"
    g diff --binary "$base" "$actual"
  } > "$out.tmp"
  mv "$out.tmp" "$out"
  cp "$out" "$APPLIED/"
  log "saved $out ($(g diff --shortstat "$base" "$actual"))"
  mapfile -t all < <(list_patches "$PATCHES")
  [[ "$(tree_with "${all[@]}")" == "$actual" ]] \
    || warn "patches/ applied in name order do not reproduce repo/ (overlapping patches?); merge them into one"
  log "commit the patch, then run install.sh to rebuild the agent skills and re-run Crew setup"
  exit 0
fi

if (( UPDATE )); then
  if [[ -z "$UPDATE_REF" ]]; then
    g fetch --quiet --tags origin
    g remote set-head origin --auto >/dev/null
  fi
  old="$(g rev-parse --short HEAD)"
  checkout_clean "${UPDATE_REF:-origin/HEAD}" \
    || die "repo/ has edits not saved in patches/; run --save-patch <name> (or discard them) first"
  g rev-parse HEAD > "$REF_FILE"
  PINNED="$(cat "$REF_FILE")"
  log "updated $old -> $(g describe --tags --always); commit $REF_FILE"
elif [[ "$(g rev-parse HEAD)" != "$PINNED"* ]]; then
  # `ref` changed (a template update or a pull): follow it.
  if checkout_clean "$PINNED"; then
    log "moved repo/ to the pinned ref $(g describe --tags --always)"
  else
    warn "repo/ is not at the pinned ref ${PINNED:0:7} and has unsaved edits; left as is"
  fi
fi

sync_patches

# ── 2. Config and vault ─────────────────────────────────────────────────────
mkdir -p "$(dirname "$ENV_FILE")"
[[ -e "$ENV_FILE" ]] || { : > "$ENV_FILE"; log "created $ENV_FILE (add the API keys listed in README.md)"; }
chmod 600 "$ENV_FILE"

env_get() { grep -m1 "^$1=" "$ENV_FILE" | cut -d= -f2- || true; }
# env_set KEY VALUE: replace the KEY= line, or append it.
env_set() {
  python3 -I - "$ENV_FILE" "$1" "$2" <<'PY'
import sys, pathlib
path, key, value = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]
lines = path.read_text().splitlines()
new = f"{key}={value}"
for i, line in enumerate(lines):
    if line.startswith(key + "="):
        lines[i] = new
        break
else:
    lines.append(new)
path.write_text("\n".join(lines) + "\n")
PY
}

[[ "$(env_get OBSIDIAN_VAULT_PATH)" == "$VAULT" ]] || env_set OBSIDIAN_VAULT_PATH "$VAULT"
# Settings: environment wins, then .env, then the default.
for spec in "OSB_VAULT_OWNER:$(git config user.name || echo Owner)" "OSB_VAULT_PRESET:builder" "OSB_VAULT_STYLE:obsidian" "OSB_CREW_AGENTS:claude vibe"; do
  key="${spec%%:*}"; default="${spec#*:}"
  value="${!key:-$(env_get "$key")}"
  value="${value:-$default}"
  [[ "$(env_get "$key")" == "$value" ]] || env_set "$key" "$value"
  printf -v "$key" '%s' "$value"
done

# The vault: the obsidian-second-brain bootstrap (folders, Bases, Home.md...) runs
# once, into a temp dir; only files the vault does not have yet are copied in, so
# the files this project ships (AGENTS.md, Templates/, the boards...) always win.
mkdir -p "$VAULT"
if git -C "$WORKSPACE" rev-parse --is-inside-work-tree >/dev/null 2>&1 \
   && ! git -C "$WORKSPACE" check-ignore -q "$VAULT/Daily/.privacy-probe"; then
  warn "the workspace .gitignore does not keep $VAULT private (Daily/ is not ignored); check its vault rules"
fi
if [[ ! -e "$VAULT/$BOOTSTRAP_MARKER" ]]; then
  log "bootstrapping vault ($OSB_VAULT_PRESET preset, $OSB_VAULT_STYLE layout, owner $OSB_VAULT_OWNER)"
  tmp="$(mktemp -d)"
  (cd "$REPO" && python3 -I scripts/bootstrap_vault.py --path "$tmp/vault" --name "$OSB_VAULT_OWNER" \
     --preset "$OSB_VAULT_PRESET" --style "$OSB_VAULT_STYLE" </dev/null >/dev/null)
  added=0 kept=0
  while IFS= read -r -d '' file; do
    rel="${file#"$tmp/vault/"}"
    skip=0
    for s in "${BOOTSTRAP_SKIP[@]}"; do [[ "$rel" == "$s" ]] && skip=1; done
    if (( skip )) || [[ -e "$VAULT/$rel" ]]; then kept=$((kept + 1)); continue; fi
    mkdir -p "$(dirname "$VAULT/$rel")"
    cp -p "$file" "$VAULT/$rel"
    added=$((added + 1))
    # Home.md links the skipped Engineering board: point it at the Proposals
    # board when the project has one, else drop the link.
    if [[ "$rel" == Home.md ]]; then
      if [[ -f "$VAULT/Boards/Proposals.md" ]]; then
        sed -i 's#\[\[Boards/Engineering|[^]]*\]\]#[[Boards/Proposals|📋 Proposals]]#' "$VAULT/Home.md"
      else
        sed -i '/\[\[Boards\/Engineering|/d' "$VAULT/Home.md"
      fi
    fi
  done < <(find "$tmp/vault" -type f -print0)
  rm -rf "$tmp"
  date -u +%Y-%m-%dT%H:%MZ > "$VAULT/$BOOTSTRAP_MARKER"
  log "vault: $added files added, $kept already provided by the project"
else
  log "vault already bootstrapped: $VAULT"
fi

# ensure_link LINK TARGET: make LINK a symlink to TARGET (a persistent dir under
# ~/.ai). A real directory at LINK has its content moved into TARGET first;
# a name present in both aborts rather than overwrite anything.
ensure_link() {
  local link="$1" target="$2" item conflicts=()
  mkdir -p "$target" "$(dirname "$link")"
  if [[ -L "$link" ]]; then
    [[ "$link" -ef "$target" ]] || warn "$link links elsewhere than $target; left as is"
    return 0
  fi
  if [[ -d "$link" ]]; then
    find "$link" -mindepth 1 -type d -empty -delete
    for item in "$link"/* "$link"/.[!.]*; do
      [[ -e "$item" && -e "$target/$(basename "$item")" ]] && conflicts+=("$(basename "$item")")
    done
    (( ${#conflicts[@]} == 0 )) || die "$link and $target both contain: ${conflicts[*]}; merge by hand"
    for item in "$link"/* "$link"/.[!.]*; do
      [[ -e "$item" ]] && { log "moving $item -> $target/"; mv "$item" "$target/"; }
    done
    rmdir "$link"
  elif [[ -e "$link" ]]; then
    die "$link exists and is not a directory"
  fi
  ln -s "$target" "$link"
  log "linked $link -> $target"
}

# strip_hooks FILE MARKER: drop every hook (any event) whose command contains
# MARKER from a Claude settings.json; other hooks untouched.
strip_hooks() {
  [[ -s "$1" ]] || return 0
  python3 -I - "$1" "$2" <<'PY'
import json, sys, pathlib
path, marker = pathlib.Path(sys.argv[1]), sys.argv[2]
data = json.loads(path.read_text())
hooks = data.get("hooks") or {}
removed = 0
for event in list(hooks):
    for group in hooks[event]:
        kept = [h for h in group.get("hooks", []) if marker not in h.get("command", "")]
        removed += len(group.get("hooks", [])) - len(kept)
        group["hooks"] = kept
    hooks[event] = [g for g in hooks[event] if g.get("hooks")]
    if not hooks[event]:
        del hooks[event]
if "hooks" in data and not hooks:
    del data["hooks"]
if removed:
    path.write_text(json.dumps(data, indent=2) + "\n")
    print(f"[second-brain] removed {removed} hook(s) matching {marker} from {path}")
PY
}

# Python for helpers that record their interpreter in agent hooks (crew.py):
# the image's, never a project venv that happens to be first on PATH.
PYTHON="${OSB_PYTHON:-}"
for candidate in /usr/local/bin/python3 /usr/bin/python3; do
  [[ -n "$PYTHON" ]] && break
  [[ -x "$candidate" ]] && PYTHON="$candidate"
done
[[ -n "$PYTHON" ]] || die "no system python3 found; set OSB_PYTHON"

# ── 3. Claude Code ──────────────────────────────────────────────────────────
# ~/.claude -> CLAUDE_CONFIG_DIR, so tools that hardcode ~/.claude (crew.py) land
# in the real config.
ensure_link "$HOME/.claude" "$CLAUDE_HOME"

# The skill folder carries .claude-plugin/plugin.json, so Claude Code loads it
# as a plugin: commands, hooks (SessionStart, PostToolUse, PostCompact) and the
# vault MCP server all come from there. Only the skill link is ours to make.
skill_link="$CLAUDE_HOME/skills/$SKILL"
mkdir -p "$CLAUDE_HOME/skills"
[[ ! -e "$skill_link" || -L "$skill_link" ]] || die "$skill_link is a real directory; move or remove it"
# Relative (-r): the IDE sees ~/.ai a second time as /app/<id>/.ai, and an
# absolute link through ~/.ai hands its file watcher the same folder under two
# paths, which fsnotifier treats as table corruption (exit 3, then "File watcher
# failed repeatedly and has been disabled").
ln -sfnr "$REPO" "$skill_link"
log "claude: skill linked (commands, hooks and MCP come from its plugin manifest)"

# ── 4. Mistral Vibe: project-level .agents/skills ───────────────────────────
# Vibe reads <project>/.agents/skills (and .vibe/skills); the build turns the
# skill's commands into cross-agent skills there (gitignored).
(cd "$REPO" && bash scripts/build.sh --platform agent-skills >/dev/null)
dist="$REPO/dist/agent-skills/skills"
[[ -d "$dist" ]] || die "agent-skills build produced no $dist"

target="$WORKSPACE/.agents/skills"
manifest="$target/$MANIFEST_NAME"
mkdir -p "$target"
if [[ -f "$manifest" ]]; then
  while IFS= read -r name; do
    [[ -n "$name" && "$name" != */* && "$name" != .* ]] || continue
    rm -rf "${target:?}/$name"
  done < "$manifest"
fi
: > "$manifest.tmp"
n=0
for d in "$dist"/*/; do
  name="$(basename "$d")"
  if [[ -e "$target/$name" ]]; then warn "skipping $target/$name (exists, not installed by this script)"; continue; fi
  cp -R "$d" "$target/$name"
  printf '%s\n' "$name" >> "$manifest.tmp"; n=$((n + 1))
done
mv "$manifest.tmp" "$manifest"
log "agents: $n skills in $target"

# ── 5. Crew: shared logbook in <vault>/wiki/team, hooks for each agent ──────
# crew.py merges its hooks into existing configs and replaces only its own
# marked sections, so re-running is safe. Claude's config is reached through
# the ~/.claude link above; Vibe's through VIBE_HOME.
if [[ "$OSB_CREW_AGENTS" == none ]]; then
  log "crew: disabled (OSB_CREW_AGENTS=none)"
else
  # crew.py copies itself to ~/.config/crew (hardcoded) and its hooks run that
  # copy; the link keeps it and the read cursors across rebuilds.
  ensure_link "$HOME/.config/crew" "$AI_HOME/common/crew"
  # crew.py matches its own hooks by exact command, so a changed interpreter or
  # path would add a second set; clear ours first and let setup write them fresh.
  strip_hooks "$CLAUDE_HOME/settings.json" "/.config/crew/crew.py"
  read -ra crew_agents <<< "$OSB_CREW_AGENTS"
  crew_log="$STATE/crew-setup.log"
  VIBE_HOME="$VIBE_DIR" "$PYTHON" "$REPO/scripts/crew.py" setup --vault "$VAULT" --agents "${crew_agents[@]}" \
    </dev/null > "$crew_log" 2>&1 || { cat "$crew_log" >&2; die "crew setup failed"; }
  log "crew: logbook $VAULT/wiki/team, agents: ${crew_agents[*]} (output: $crew_log)"
fi

# ── 6. Note checker under Mistral Vibe: a marked post_tool block in hooks.toml ──
# The checker (hooks/validate-ai-first.sh, patched by checker-vibe) recognises
# Vibe's post_tool payload itself. Like Crew, only our marked block is touched.
mkdir -p "$VIBE_DIR"
python3 -I - "$VIBE_DIR/hooks.toml" "$REPO/hooks/validate-ai-first.sh" "$ENV_FILE" <<'PY'
import json, pathlib, re, sys, tomllib
path, hook, env_file = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]
text = path.read_text(encoding="utf-8") if path.exists() else ""
begin, end = "# OSB-CHECKER begin", "# OSB-CHECKER end"
command = f"OBSIDIAN_ENV_FILE={env_file} bash {hook}"
block = (f"{begin}\n[[hooks]]\nname = \"osb-ai-first-check\"\ntype = \"post_tool\"\nmatch = \"*\"\n"
         f"command = {json.dumps(command)}\ntimeout = 15\n"
         "description = \"obsidian-second-brain: AI-first note checker for vault writes\"\n"
         f"{end}\n")
pattern = re.compile(re.escape(begin) + r".*?" + re.escape(end) + r"\n?", re.S)
if text.count(begin) != text.count(end) or text.count(begin) > 1:
    sys.exit(f"{path}: broken OSB-CHECKER markers; repair them before retrying")
new = pattern.sub(block, text) if begin in text else (text.rstrip("\n") + "\n\n" + block if text.strip() else block)
tomllib.loads(new)
if new != text:
    path.write_text(new, encoding="utf-8")
PY
log "vibe: note checker hook in $VIBE_DIR/hooks.toml"

log "done: $(g describe --tags --always), vault $VAULT"
