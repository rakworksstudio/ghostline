Rebuild the GHOSTLINE web packs from `$STL_DATA_DIR`:

1. Run `python -m pipeline.build_pack --out web/public/packs` (implemented from Day 1; for now use `pipeline/probe_rounds.py` as the smoke test).
2. Print a summary table: series processed, games, rounds, defensive setup casts, clusters per (team, map), maps covered, wall-clock time.
3. Confirm that every file written under `web/public/packs/` contains aggregates only (no per-cast coordinate rows, no player-level raw events, no timestamps more precise than needed for display).
4. Run `scripts/check_no_data_leak.sh` and report its output.
5. Commit message suggestion: `feat(pipeline): rebuild aggregate packs (<N> series, <M> rounds)`.
