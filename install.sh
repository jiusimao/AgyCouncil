#!/usr/bin/env bash
# AgyCouncil installer for macOS / Linux.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DST="$HOME/.gemini/config/skills/review"
RULE_DST_DIR="$HOME/.gemini/config/rules"
LOCAL_CFG="$SKILL_DST/config/engines.local.json"
RUNNER="$SKILL_DST/scripts/run_cli_agent.py"

echo "AgyCouncil installer"
echo "===================="

# 1) Preserve an existing engines.local.json so upgrades never wipe user keys.
BACKUP=""
if [ -f "$LOCAL_CFG" ]; then
  BACKUP="$(mktemp -t agycouncil-engines-XXXXXX.json)"
  cp "$LOCAL_CFG" "$BACKUP"
  echo "Detected existing engine config, backed up to: $BACKUP"
fi

mkdir -p "$(dirname "$SKILL_DST")" "$RULE_DST_DIR"
rm -rf "$SKILL_DST"
cp -R "$ROOT/skills/review" "$SKILL_DST"
cp "$ROOT/rules/review-shortcut.md" "$RULE_DST_DIR/review-shortcut.md"

# 2) Restore the backup, or seed the template on a fresh install.
mkdir -p "$SKILL_DST/config"
if [ -n "$BACKUP" ] && [ -f "$BACKUP" ]; then
  cp "$BACKUP" "$LOCAL_CFG"
  rm -f "$BACKUP"
  chmod 600 "$LOCAL_CFG" || true
  echo "Engine config preserved: $LOCAL_CFG"
elif [ -f "$SKILL_DST/config/engines.example.json" ]; then
  cp "$SKILL_DST/config/engines.example.json" "$LOCAL_CFG"
  chmod 600 "$LOCAL_CFG" || true
  echo "Engine config template created: $LOCAL_CFG"
fi

PY="$(command -v python3 || command -v python || true)"
if [ -z "$PY" ]; then
  echo "WARNING: python3 not found on PATH; install Python >= 3.10 first." >&2
fi

cat <<EOF

Installed to:
  Skill : $SKILL_DST
  Rule  : $RULE_DST_DIR/review-shortcut.md
  Config: $LOCAL_CFG

NEXT (required): finish the three-engine setup
  1) Self-check:
     ${PY:-python3} "$RUNNER" --doctor
  2) For every engine reported as not ready, either sign in with that CLI,
     or fill base_url + api_key + model in:
     $LOCAL_CFG
  3) Re-test (sends one tiny request per engine):
     ${PY:-python3} "$RUNNER" --doctor --probe

Then start a new Antigravity conversation and say '评审：...' or '轻量评审：...'.
EOF
