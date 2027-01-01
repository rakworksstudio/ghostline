Rebuild the GHOSTLINE web packs from `$STL_DATA_DIR`:

1. Build the derived artifacts if needed (`python -m pipeline.build_derive --workers 8`, `python -m pipeline.mapcal`, `python -m pipeline.build_attack_casts --workers 4`), then run `python -m pipeline.build_pack --out web/public/packs` (it runs `pipeline.playbook` and `pipeline.counter` internally, writes the aggregate cards, then `pipeline.schematic` → `maps_geometry.json` and `pipeline.ghost_samples` → bounded `ghost/*.json` excerpts, validating every file with `pipeline.emit`; pass `--no-extras` to skip the last two).
2. Print a summary table: series processed, games, rounds, defensive setup casts, clusters per (team, map), maps covered, wall-clock time.
3. Confirm that every file written under `web/public/packs/` contains aggregates only (no per-cast coordinate rows, no player-level raw events, no timestamps more precise than needed for display).
4. Run `scripts/check_no_data_leak.sh` and report its output.
5. Commit message suggestion: `feat(pipeline): rebuild aggregate packs (<N> series, <M> rounds)`.
