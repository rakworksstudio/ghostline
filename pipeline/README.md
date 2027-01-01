# pipeline/ — GRID VALORANT → aggregate packs

Python 3.12. Reads the official GRID starter repo from `STL_DATA_DIR` (default `../stl-hackathon-2026-grid-starter`, **outside** this repo) and writes derived artifacts to `.derive/` (git-ignored). Only aggregates will be committed to `web/public/packs/` (Day 3–5).

## Status

| Module | Status | What it does |
|---|---|---|
| `probe_rounds.py` | ✅ Day 0 | validated probe on series 2972936 and 2819690 |
| `common.py` | ✅ Day 1 | `STL_DATA_DIR` / `.derive` paths, `SETUP_UTIL`, pool events, streaming helpers |
| `ingest.py` | ✅ Day 1 | pool = VCT Americas 2025 + Game Changers NA 2026 (188 series, 6 invalid excluded) → `.derive/index.json` |
| `rounds.py` | ✅ Day 1 | event-sourced round reconstruction (single pass, rollbacks, `games[-1]`, round-actor round no., half-time sides, void rounds) |
| `casts.py` | ✅ Day 1 | supplement join → defender setup casts `0 <= t <= 25 s`, quality-aware position, 1 Hz / 5 Hz precision class |
| `verify.py` | ✅ Day 1 | round count / winner / map / game-number check against `meta/games.csv` |
| `build_derive.py` | ✅ Day 1 | batch runner over the pool → `.derive/rounds.jsonl.gz`, `setup_casts.jsonl.gz`, `series_stats.json`, `verify_report.json`, `summary.json` |
| `mapcal.py` | ✅ Day 2 | anchor-checked minimap calibration (`u <- world_y`, `v <- world_x`) → `.derive/calibration.json` |
| `timeline.py` | ✅ Day 2 (Junie CLI) | Ghost Round timeline JSON: freeze-time standing, 0–25 s casts with aim + UV, plant + site; `--sample N` |
| `preview_map.py` | ✅ Day 2 | renders calibration previews + contact sheet into `.derive/mapimg/` |
| `setups.py`, `confidence.py`, `counter.py`, `build_pack.py` | ⏳ Day 3–5 | clustering, Wilson / split-half confidence, counter compiler, web packs |

## Commands

```bash
pip install -r pipeline/requirements.txt
export STL_DATA_DIR=../stl-hackathon-2026-grid-starter

python -m pipeline.probe_rounds 2972936 2819690          # Day-0 smoke (probe_rounds.py)
python -m pipeline.ingest                                 # .derive/index.json
python -m pipeline.build_derive --workers 8               # Day-1 batch: 182 series ≈ 90 s
python -m pipeline.mapcal                                 # Day-2 calibration -> .derive/calibration.json
python -m pipeline.preview_map                            # overlays -> .derive/mapimg/contact_sheet.png
python -m pipeline.timeline --sample 12                   # Ghost Round samples -> .derive/ghost_rounds/
python -m pipeline.timeline --series 2972936 --game 1 --round 4 --out /tmp/round.json
python -m pytest -q pipeline/tests                        # unit + integration tests
bash scripts/check_no_data_leak.sh                        # must print nothing
```

## Day-1 output schema (`.derive/`, git-ignored)

- `rounds.jsonl.gz` — one reconstructed round: `series_id, game_id, game_number, round, map, bounds, started_at, action_start, teams{tid:{name,side,money,loadout}}, players{pid:{name,team,character,side,x,y}}, winner_team_id, win_type, winner_side, plant{x,y,player_id}`.
- `setup_casts.jsonl.gz` — `series_id, game_id, round, map, player_id, name, character, team_id, team_name, ability, kind (placed|thrown), slot, quality, position_source (interpolated|frame), precision (low-1hz|high-5hz), t, x, y, z, vx, vy, vz`.
- `verify_report.json` — comparison with `meta/games.csv`; 0 issues in the 182-series pool.
- `summary.json` — aggregate counters (rounds, plants, casts, maps, timing, validation).
- `calibration.json` — per map `uv` constants, anchors, candidate metrics; `ghost_rounds/` — sample timelines.

## Day-1 numbers (verified 2027-01-01)

182 valid series (of 188; 6 `session_valid=false` excluded) · 441 games · **9,144 rounds** (= `rounds_expected`) · 6,248 plants · **17,271 defender setup casts** (placed 10,995 · thrown 6,276) in the first 25 s · median 2.96 s, p90 19.52 s · 2 void rounds (started, never won, reported separately) · 0 validation issues · 87 s on 8 workers.

See `docs/DATA_NOTES.md` for the rollback list, precision split and the Day-2 map calibration results.

Safety: `scripts/check_no_data_leak.sh` guards every commit (no `.zst`, `.jsonl`, `meta/`, `series.csv`, parquet, `.derive/`); `pipeline/emit.py` will refuse per-cast rows when the web pack writer lands (Day 3–5).
