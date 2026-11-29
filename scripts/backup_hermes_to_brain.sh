#!/usr/bin/env bash
set -euo pipefail
REPO="/root/chipai-brain"
cd "$REPO"
mkdir -p hermes-backup/skills hermes-backup/memories
rsync -a --delete --exclude='*.lock' /root/.hermes/skills/ hermes-backup/skills/
rsync -a --delete --exclude='*.lock' /root/.hermes/memories/ hermes-backup/memories/
git add hermes-backup
if ! git diff --cached --quiet; then
  git commit -m "chore(backup): sync Hermes skills and memories"
  git push origin main
else
  echo "No Hermes backup changes."
fi
