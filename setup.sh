#!/usr/bin/env bash
# Install the actual skill directories. No secret storage or shell config loading.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
TARGETS=()
if [ "$#" -eq 0 ]; then
  TARGETS=("$ROOT/.agents/skills")
else
  while [ "$#" -gt 0 ]; do
    case "$1" in
      --target) [ "$#" -ge 2 ] || { echo "Missing target" >&2; exit 2; }; TARGETS+=("$2"); shift 2;;
      --global) TARGETS+=("$HOME/.claude/skills" "$HOME/.agents/skills" "$HOME/.codex/skills" "$HOME/.gemini/antigravity/skills"); shift;;
      --help) echo "Usage: bash setup.sh [--target DIR] [--global]"; exit 0;;
      *) echo "Unknown option: $1" >&2; exit 2;;
    esac
  done
fi
for target in "${TARGETS[@]}"; do
  mkdir -p "$target"
  for skill in "$ROOT"/skills/*/; do
    [ -f "${skill}SKILL.md" ] || continue
    dest="$target/$(basename "$skill")"
    if [ -e "$dest" ] || [ -L "$dest" ]; then
      if [ -L "$dest" ] && [ "$(readlink "$dest")" = "${skill%/}" ]; then continue; fi
      printf 'Skipping existing path: %s\n' "$dest" >&2
      continue
    fi
    ln -s "${skill%/}" "$dest"
  done
  printf 'Skills installed into %s\n' "$target"
done
printf '%s\n' 'Use environment variables or your secret manager for optional API keys; setup never stores keys.'
