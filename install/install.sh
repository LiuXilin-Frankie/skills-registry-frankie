#!/usr/bin/env bash
# Install this harness archive into user-level agent configuration (macOS and Linux).
#
# Usage: install/install.sh [--tools <id,id,...|all>] [--dry-run]
#
# The archive fully owns the locations listed in dist/manifest.tsv for each selected
# tool: entries that are not in the archive are removed. Dot entries and the names
# in the keep column are never touched. Every change is previewed, needs
# confirmation, and is backed up first. Unselected tools are left untouched.
#
# If this script fails, do not finish the installation by hand. Fix the script and
# run it again.

set -euo pipefail

REPO_DIR=$(cd "$(dirname "$0")/.." && pwd)
DIST="$REPO_DIR/dist"
TOOLS_ARG=""
DRY_RUN=0

die() { echo "error: $*" >&2; exit 1; }

cold_review_note() { # report the extra reviewers of the cold-review skill; changes nothing
  echo
  if [ -n "${COLD_REVIEW_CLI:-}" ]; then
    echo "Cold review: COLD_REVIEW_CLI=$COLD_REVIEW_CLI"
  else
    echo "Cold review: COLD_REVIEW_CLI is not set; reviews use the same-tool subagent only."
  fi
  if [ -n "${PLAN_REVIEW_CLI:-}" ]; then
    echo "Cold review: PLAN_REVIEW_CLI=$PLAN_REVIEW_CLI is no longer read; it was renamed to COLD_REVIEW_CLI."
  fi
  echo 'To set, change, or test the reviewers, ask your agent: "Use cold-review to check my reviewer setup."'
}

while [ $# -gt 0 ]; do
  case "$1" in
    --tools) [ $# -ge 2 ] || die "--tools needs a value"; TOOLS_ARG=$2; shift 2 ;;
    --tools=*) TOOLS_ARG=${1#--tools=}; shift ;;
    --dry-run) DRY_RUN=1; shift ;;
    -h|--help) sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) die "unknown argument: $1" ;;
  esac
done

for f in targets.tsv skills.tsv manifest.tsv; do
  [ -f "$DIST/$f" ] || die "dist/$f is missing; run python3 scripts/build.py on the maintainer machine"
done
[ -n "${HOME:-}" ] || die "HOME is not set"
command -v tar >/dev/null || die "tar is required"
if command -v curl >/dev/null; then FETCH=curl
elif command -v wget >/dev/null; then FETCH=wget
else die "curl or wget is required"; fi

# --- Select tools -------------------------------------------------------------

TARGET_IDS=$(grep -v '^#' "$DIST/targets.tsv" | cut -f1)
if [ -z "$TOOLS_ARG" ]; then
  echo "Which tools should this archive manage on this machine?"
  i=1
  while IFS=$'\t' read -r id name; do
    echo "  $i) $id - $name"
    i=$((i + 1))
  done < <(grep -v '^#' "$DIST/targets.tsv")
  printf 'Enter numbers or ids separated by commas, or "all": '
  read -r TOOLS_ARG || die "no selection"
fi

SELECTED=""
if [ "$TOOLS_ARG" = "all" ]; then
  SELECTED=$TARGET_IDS
else
  for item in $(echo "$TOOLS_ARG" | tr ',' ' '); do
    id=""
    case "$item" in
      *[!0-9]*) echo "$TARGET_IDS" | grep -qx "$item" && id=$item ;;
      *) id=$(echo "$TARGET_IDS" | sed -n "${item}p") ;;
    esac
    [ -n "$id" ] || die "unknown tool: $item"
    echo "$SELECTED" | grep -qx "$id" || SELECTED=$(printf '%s\n%s' "$SELECTED" "$id")
  done
fi
SELECTED=$(echo "$SELECTED" | sed '/^$/d')
[ -n "$SELECTED" ] || die "no tools selected"
is_selected() { echo "$SELECTED" | grep -qx "$1"; }

# --- Stage skills ---------------------------------------------------------------

WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
STAGE="$WORK/skills"
mkdir -p "$STAGE" "$WORK/downloads" "$WORK/extract"

fetch() {
  if [ "$FETCH" = curl ]; then curl -fsSL --retry 2 -o "$2" "$1"
  else wget -q -O "$2" "$1"; fi
}

echo "Staging skills..."
while IFS=$'\t' read -r name kind spath repo commit; do
  if [ "$kind" = local ]; then
    cp -R "$REPO_DIR/$spath" "$STAGE/$name"
  else
    key="${repo//\//__}-$commit"
    archive="$WORK/downloads/$key.tar.gz"
    if [ ! -f "$archive" ]; then
      fetch "https://codeload.github.com/$repo/tar.gz/$commit" "$archive" \
        || die "download failed: $repo@$commit"
    fi
    top="${repo#*/}-$commit"
    dest="$WORK/extract/$key"
    mkdir -p "$dest"
    tar -xzf "$archive" -C "$dest" "$top/$spath" 2>/dev/null \
      || die "$spath not found in $repo@$commit"
    cp -R "$dest/$top/$spath" "$STAGE/$name"
  fi
  [ -f "$STAGE/$name/SKILL.md" ] || die "staged skill $name has no SKILL.md"
done < <(grep -v '^#' "$DIST/skills.tsv")

# --- Plan -----------------------------------------------------------------------

PLAN="$WORK/plan.tsv"
: > "$PLAN"

resolve() { # env default relpath -> absolute path
  local env=$1 default=$2 rel=$3 base
  if [ "$env" != "-" ] && [ -n "${!env:-}" ]; then base=${!env}
  elif [ "$default" = "." ]; then base=$HOME
  else base="$HOME/$default"; fi
  echo "$base/$rel"
}

exists() { [ -e "$1" ] || [ -L "$1" ]; }

plan_write() { # tool src dest
  if exists "$3"; then printf 'replace\t%s\t%s\t%s\n' "$1" "$2" "$3" >> "$PLAN"
  else printf 'add\t%s\t%s\t%s\n' "$1" "$2" "$3" >> "$PLAN"; fi
}

plan_mirror() { # tool src_dir(or -) dest_dir keep
  local tool=$1 src=$2 dest=$3 keep=$4 entry name
  if [ -d "$dest" ]; then
    for entry in "$dest"/*; do
      exists "$entry" || continue
      name=${entry##*/}
      case ",$keep," in *",$name,"*) continue ;; esac
      if [ "$src" = "-" ] || ! exists "$src/$name"; then
        printf 'remove\t%s\t-\t%s\n' "$tool" "$entry" >> "$PLAN"
      fi
    done
  fi
  if [ "$src" != "-" ]; then
    for entry in "$src"/*; do
      exists "$entry" || continue
      plan_write "$tool" "$entry" "$dest/${entry##*/}"
    done
  fi
}

while IFS=$'\t' read -r tool kind src env default rel keep; do
  is_selected "$tool" || continue
  dest=$(resolve "$env" "$default" "$rel")
  case "$kind" in
    skills) plan_mirror "$tool" "$STAGE" "$dest" "$keep" ;;
    dir)
      [ "$src" = "-" ] || src="$REPO_DIR/$src"
      plan_mirror "$tool" "$src" "$dest" "$keep" ;;
    file)
      if [ "$src" = "-" ]; then
        if exists "$dest"; then printf 'remove\t%s\t-\t%s\n' "$tool" "$dest" >> "$PLAN"; fi
      else
        plan_write "$tool" "$REPO_DIR/$src" "$dest"
      fi ;;
  esac
done < <(grep -v '^#' "$DIST/manifest.tsv")

# --- Preview --------------------------------------------------------------------

echo
echo "Planned changes (add / replace / remove):"
for tool in $SELECTED; do
  echo "[$tool]"
  rows=$(awk -F'\t' -v t="$tool" '$2 == t { printf "  %-8s %s\n", $1, $4 }' "$PLAN")
  if [ -n "$rows" ]; then echo "$rows"; else echo "  (nothing to change)"; fi
done

if is_selected codex; then
  codex_home=$(resolve CODEX_HOME .codex "")
  if exists "${codex_home%/}/AGENTS.override.md"; then
    echo
    echo "warning: ${codex_home%/}/AGENTS.override.md exists; Codex reads it instead of AGENTS.md."
  fi
fi

unselected=$(echo "$TARGET_IDS" | while read -r id; do is_selected "$id" || echo "$id"; done | tr '\n' ' ')
if [ -n "${unselected// /}" ]; then
  echo
  echo "Not selected, left untouched (may still hold content from an earlier install): $unselected"
fi

if [ ! -s "$PLAN" ]; then
  echo
  echo "Nothing to change."
  cold_review_note
  exit 0
fi
if [ "$DRY_RUN" = 1 ]; then
  echo
  echo "Dry run: no changes made."
  cold_review_note
  exit 0
fi

echo
printf 'Apply these changes? Existing items are backed up first. [y/N] '
read -r answer || answer=""
case "$answer" in y|Y|yes|YES) ;; *) echo "Cancelled: no changes made."; exit 0 ;; esac

# --- Apply ----------------------------------------------------------------------

BACKUP="$HOME/.skills-registry-frankie-backups/$(date +%Y%m%d-%H%M%S)"
backed_up=0
while IFS=$'\t' read -r action tool src dest; do
  if [ "$action" != add ]; then
    mkdir -p "$BACKUP$(dirname "$dest")"
    cp -RP "$dest" "$BACKUP$dest"
    backed_up=1
    rm -rf "$dest"
  fi
  if [ "$action" != remove ]; then
    mkdir -p "$(dirname "$dest")"
    cp -R "$src" "$dest"
  fi
done < "$PLAN"

echo
echo "Done: $(wc -l < "$PLAN" | tr -d ' ') change(s) applied."
if [ "$backed_up" = 1 ]; then echo "Backup: $BACKUP"; fi
cold_review_note
