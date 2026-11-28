#!/bin/bash
# Regenerate Planner.pdf and put it on the reMarkable as the document "Planner".
#
# First run: uploads a new document.
# Later runs: backs up the tablet copy to backups/, then swaps the PDF in
# place so handwriting on the pages is kept.
#
#   REMOTE_DIR=/Some/Folder ./push.sh    # if Planner is not at the top level
set -euo pipefail
cd "$(dirname "$0")"
REMOTE_DIR="${REMOTE_DIR:-/}"
doc="${REMOTE_DIR%/}/Planner"

./planner.py

# Listing the folder also proves rmapi can reach the cloud before we decide
# whether the document exists.
listing="$(rmapi ls "$REMOTE_DIR")"

if printf '%s\n' "$listing" | grep -qx $'\\[f\\]\tPlanner'; then
  backup="backups/$(date +%Y%m%d-%H%M%S)"
  mkdir -p "$backup"
  (cd "$backup" && rmapi get "$doc")
  # --content-only replaces the PDF and keeps annotations. Never use --force here.
  rmapi put --content-only Planner.pdf "$REMOTE_DIR"
else
  rmapi put Planner.pdf "$REMOTE_DIR"
fi
