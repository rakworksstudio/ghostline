# Rule: GRID data license (always on)

- The GRID starter data (`../stl-hackathon-2026-grid-starter`) is licensed for building and demoing this hackathon project **during the hackathon only**. No redistribution, no mirrors, no commercial use, no use after the hackathon ends.
- NEVER create, edit, stage or commit any file that contains raw or per-row data from it: `.zst`, `.jsonl`, `meta/*.csv`, `series.csv`, parquet/sqlite/duckdb, caches, snapshots.
- You MAY commit: source code, charts/screenshots, and **aggregate results** (counts, frequencies, cluster centres, intervals, raster grids, sample ids such as series ids and round numbers).
- Any derived file goes in `.derive/` (git-ignored) or `web/public/packs/` (aggregates only).
- If you ever see a data file staged (`git diff --cached --name-only` shows `.zst`, `.jsonl`, `.parquet`, `meta/`, `series.csv`): STOP, unstage it, and tell the user. Do not push.
- Small excerpts may be shown in the demo/screenshots to judges, but keep them minimal (a few rounds, never a whole match file).
- The only committed exception is `web/public/packs/ghost/<slug>/<map>.json` (licence §4(b) demo excerpt): written only by `pipeline.emit.write_ghost_excerpt`, capped at 3 top setups × 3 rounds per team–map, 10 standing rows and 24 cast rows per round, no raw GRID keys. Everything else under `packs/` stays aggregate-only via `emit.validate_aggregate`.
