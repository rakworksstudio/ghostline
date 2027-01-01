#!/usr/bin/env bash
# Fails if any GRID data file (or derived extract) is staged for commit or already tracked.
# Run BEFORE every commit. Prints nothing and exits 0 when clean.
set -euo pipefail
cd "$(dirname "$0")/.."
PATTERN='\.(zst|jsonl|parquet|sqlite|sqlite3|duckdb)$|stl-hackathon|(^|/)series\.csv$|(^|/)meta/[^/]+\.csv$|^\.derive/'

bad=0
for list in "git ls-files --cached" "git diff --cached --name-only" "git ls-files --others --exclude-standard"; do
  hits=$($list 2>/dev/null | grep -Ei "$PATTERN" || true)
  if [ -n "$hits" ]; then
    echo "DATA LEAK RISK via [$list]:" >&2
    echo "$hits" | sed 's/^/  /' >&2
    bad=1
  fi
done
if [ "$bad" -ne 0 ]; then
  echo "STOP: do not commit. Remove the files from staging/tracking (and from history if already committed)." >&2
  exit 1
fi
exit 0
