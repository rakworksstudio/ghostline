#!/usr/bin/env bash
# Clone the official Sky's The Limit 2026 GRID starter data NEXT TO the project (never inside it).
# Usage: scripts/fetch_data.sh [meta|val|c9|all]   (default: meta — fast, ~7 MB)
set -euo pipefail

MODE="${1:-meta}"
DEST="${STL_DATA_DIR:-$(cd "$(dirname "$0")/../.." && pwd)/stl-hackathon-2026-grid-starter}"
REPO="https://github.com/cloud9esports/stl-hackathon-2026-grid-starter.git"

if [ ! -d "$DEST/.git" ]; then
  echo "[fetch_data] cloning $REPO -> $DEST"
  git clone --filter=blob:none --sparse "$REPO" "$DEST"
fi
cd "$DEST"

case "$MODE" in
  meta)
    # metadata + series indexes only (no event feeds)
    git sparse-checkout set --no-cone '/README.md' '/AGENTS.md' '/LICENSE.md' '/meta/*' '/val/series.csv' '/lol/series.csv' '/val-ability-supplements/README.md'
    ;;
  val)
    # every VALORANT feed + ability supplement (~large; needed for the full pool)
    git sparse-checkout set --no-cone '/README.md' '/AGENTS.md' '/LICENSE.md' '/meta/*' '/val/*' '/val-ability-supplements/*'
    ;;
  c9)
    # only the Cloud9 / Cloud9 GC VALORANT series (+ meta) — small quick set
    git sparse-checkout set --no-cone '/README.md' '/AGENTS.md' '/LICENSE.md' '/meta/*' '/val/series.csv' \
      '/val/events_2748746_grid.jsonl.zst' '/val-ability-supplements/2748746.jsonl.zst' \
      '/val/events_2819690_grid.jsonl.zst' '/val-ability-supplements/2819690.jsonl.zst' \
      '/val/events_2972936_grid.jsonl.zst' '/val-ability-supplements/2972936.jsonl.zst'
    ;;
  all)
    git sparse-checkout disable
    ;;
  *)
    echo "unknown mode: $MODE (meta|val|c9|all)"; exit 2 ;;
esac

du -sh "$DEST"
echo "[fetch_data] data dir: $DEST"
echo "[fetch_data] export STL_DATA_DIR=$DEST"
