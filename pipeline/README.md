# pipeline/ — GRID VALORANT → aggregate packs

Python 3.12 (+ `zstandard`, `numpy`). Reads the official GRID starter repo from `STL_DATA_DIR` (default `../stl-hackathon-2026-grid-starter`, **outside** this repo) and writes derived artifacts to `.derive/` (git-ignored). Only **aggregates** are committed to `web/public/packs/` (guarded by `pipeline/emit.py`).

## Status

| Module | Status | What it does |
|---|---|---|
| `probe_rounds.py` | ✅ Day 0 | validated probe on series 2972936 and 2819690 |
| `common.py` | ✅ Day 1 | `STL_DATA_DIR` / `.derive` paths, `SETUP_UTIL`, pool events, streaming helpers |
| `ingest.py` | ✅ Day 1 | pool = VCT Americas 2025 + Game Changers NA 2026 (188 series, 6 invalid excluded) → `.derive/index.json` |
| `rounds.py` | ✅ Day 1 | event-sourced round reconstruction (single pass, rollbacks, `games[-1]`, round-actor round no., half-time sides, void rounds) |
| `casts.py` | ✅ Day 1 / Day 5 | defender setup casts (`0 <= t <= 25 s`) + **attacker entry/clear casts** (`0 <= t <= 30 s`, `extract_attack_casts`) |
| `verify.py` | ✅ Day 1 | round count / winner / map / game-number check against `meta/games.csv` |
| `build_derive.py` | ✅ Day 1 | batch runner over the pool → `.derive/rounds.jsonl.gz`, `setup_casts.jsonl.gz`, `series_stats.json`, `verify_report.json`, `summary.json` |
| `mapcal.py` | ✅ Day 2 | anchor-checked minimap calibration (`u <- world_y`, `v <- world_x`) → `.derive/calibration.json` |
| `timeline.py` | ✅ Day 2 (Junie CLI) | Ghost Round timeline JSON: freeze-time standing, 0–25 s casts with aim + UV, plant + site; `--sample N` |
| `preview_map.py` | ✅ Day 2 | renders calibration previews + contact sheet into `.derive/mapimg/` |
| `dataset.py` | ✅ Day 3–5 | shared loaders (`.derive/` readers) + series/game/patch/site/UV helpers |
| `confidence.py` | ✅ Day 4 | Wilson 95% CI · split-half · single-match concentration · precision weighting (5 Hz vs 1 Hz) · patch drift → `real_habit` / `likely_habit` / `mixed` / `noise` |
| `playbook.py` | ✅ Day 3 | per `(team, map)` defence setup clustering (tolerant Jaccard, 2.5 m tolerance, leader + medoid refinement) → `Setup A / B / C…` with `n`, frequency, series spread, confidence |
| `build_attack_casts.py` | ✅ Day 5 | batch runner for attacker entry/clear casts → `.derive/attack_casts.jsonl.gz` (59,901 casts / 9,085 rounds) |
| `counter.py` | ✅ Day 5 | site exposure scores · Gap Map rasters + uncovered lanes · Clear Spots · printable one-page **Scout Card** JSON (opponents + **Self-Scout Mirror** for Cloud9 / Cloud9 GC) |
| `emit.py` | ✅ Day 5 | aggregate-pack guard: refuses raw GRID fields, per-cast row shapes, non-round-ref evidence rows |
| `build_pack.py` | ✅ Day 5 | writes `web/public/packs/{index.json,selfscout.json,scout_cards/<team>/<map>.json}` (246 cards, 6.3 MB) |
| `schematic.py` | ✅ Day 6 | data-derived schematic map footprints (occupancy → blur → threshold → marching squares → simplified UV contours) + site/spawn anchors → `web/public/packs/maps_geometry.json` (13 maps, 41 KB) |
| `ghost_samples.py` | ✅ Day 6 | bounded Ghost Round demo excerpts (max 3 setups × 3 rounds per team–map: medoid + 2 closest evidence rounds, 10 standing rows, ≤24 cast rows) → `web/public/packs/ghost/<slug>/<map>.json` (232 files, 1,591 rounds, 1.54 MB) |
| `emit.py` (ghost guard) | ✅ Day 6 | `write_ghost_excerpt` / `validate_ghost_excerpt`: the only writer allowed to emit per-round positions; enforces the excerpt bounds and the raw-key ban |

## Commands

```bash
pip install -r pipeline/requirements.txt
export STL_DATA_DIR=../stl-hackathon-2026-grid-starter

python -m pipeline.probe_rounds 2972936 2819690          # Day-0 smoke
python -m pipeline.ingest                                 # .derive/index.json
python -m pipeline.build_derive --workers 8               # Day-1 batch: 182 series ≈ 90 s
python -m pipeline.mapcal                                 # Day-2 calibration -> .derive/calibration.json
python -m pipeline.preview_map                            # overlays -> .derive/mapimg/contact_sheet.png
python -m pipeline.timeline --sample 12                   # Ghost Round samples -> .derive/ghost_rounds/
python -m pipeline.build_attack_casts --workers 4         # Day-5 attacker casts -> .derive/attack_casts.jsonl.gz (≈71 s)
python -m pipeline.playbook --print                       # Day-3 Playbook -> .derive/playbook.json
python -m pipeline.playbook --team 79 --map lotus --print # one group
python -m pipeline.counter --print                        # Day-5 counter packs -> .derive/counter.json
python -m pipeline.counter --team 3429 --map lotus --print
python -m pipeline.build_pack --out web/public/packs      # Day-5/6 packs: cards + index + selfscout + maps_geometry + ghost excerpts
python -m pipeline.schematic                              # (or alone) data-derived schematic footprints -> maps_geometry.json
python -m pipeline.ghost_samples --out web/public/packs   # (or alone) bounded Ghost Round excerpts -> ghost/<slug>/<map>.json
python -m pytest -q pipeline/tests                        # 69 unit + integration tests
bash scripts/check_no_data_leak.sh                        # must print nothing
```

## `.derive/` output schema (git-ignored)

- `rounds.jsonl.gz` — one reconstructed round: `series_id, game_id, game_number, round, map, bounds, started_at, action_start, teams{tid:{name,side,money,loadout}}, players{pid:{name,team,character,side,x,y}}, winner_team_id, win_type, winner_side, plant{x,y,player_id}`.
- `setup_casts.jsonl.gz` — `series_id, game_id, round, map, player_id, name, character, team_id, team_name, ability, kind (placed|thrown), slot, quality, position_source, precision (low-1hz|high-5hz), t, x, y, z, vx, vy, vz`.
- `attack_casts.jsonl.gz` — attacker entry/clear casts (all non-movement abilities, `0 <= t <= 30 s`): same fields as setup casts minus `kind`.
- `playbook.json` — `method`, `teams[team_id]{name, maps[map]{defense_rounds, rounds_with_setup, no_setup_rounds, precision_mix, clusters[], unclustered, named_rounds}}`; each cluster: `name, label, n, frequency, round_share, series_spread, series[], site, site_mix, centroid_uv, items[], medoid, rounds[], confidence`.
- `counter.json` — per `(team, map)`: `site_exposure`, `gap_map` (32×32 `coverage`/`traffic`/`gap` rasters + `gap_lanes`), `clear_spots`, `scout_card`.
- `verify_report.json` — comparison with `meta/games.csv`; 0 issues in the 182-series pool.
- `summary.json` — aggregate counters (rounds, plants, casts, maps, timing, validation).
- `calibration.json` — per map `uv` constants, anchors, candidate metrics; `ghost_rounds/` — sample timelines.

## Committed pack schema (`web/public/packs/`, aggregates only)

- `index.json` — pool numbers, map calibration metadata (`uv`, site/spawn anchors), team index with links to cards.
- `scout_cards/<slug>/<map>.json` — the Scout Card: `team, map, self_scout (true for Cloud9 id 79 / Cloud9 GC id 3429), scope, headline, top_setups[≤3]{confidence, items, medoid, evidence_rounds}, other_setups[], site_exposure[], recommended_site/reason, gap_map{grid_n, coverage[], traffic[], gap[], gap_lanes[]}, clear_spots[], claims[], confidence_method`.
- `selfscout.json` — Cloud9 / Cloud9 GC Self-Scout Mirror card index.
- `maps_geometry.json` — per-map schematic `footprint` (simplified UV contour loops derived from all casts, plants and round-start positions — **not** Riot wall geometry), calibrated `sites` / `spawns` anchors, source counts, method.
- `ghost/<slug>/<map>.json` — **bounded demo excerpt** allowed by the starter-repo licence §4(b): per top setup ≤3 rounds (medoid + 2 highest-similarity evidence rounds). Tuple schema: `standing [side,agent,player,u,v]`, `casts [t,agent,player,ability,kind,u,v,aim_u,aim_v,precision,quality]` (`aim_*` = unit facing/launch vector, not a landing point), `plant [u,v,site] | null`. Guarded by `emit.validate_ghost_excerpt` (no raw keys; caps 3 setups × 3 rounds, 10 standing, 24 casts).

## Verified numbers (2027-01-01, Days 1–5)

Pool: 182 valid series (of 188) · 441 games · **9,144 rounds** · 6,248 plants · **17,271 defender setup casts** · 0 validation issues.

**Day 3 Playbook** (`TOLERANCE_CM=250`, `SIM_THRESHOLD=0.40`, role weight 0.15, chronological greedy leader + medoid pass):
37 teams · **270 team–map defence groups** · **1,266 named setups** · 4,274 rounds in named setups (55.5% of 7,707 setup rounds) · 576 setups with n≥3 · 80 `real_habit` clusters. Example: Cloud9 GC on Lotus — Setup A `Omen smoke + Fade haunt → A`, **15/69 setup rounds (21.7%, 95% CI 13.6–32.8%), 5 series, real_habit**; Setup B `Fade haunt + Omen smoke → A` 13/69 (18.8%), real_habit.

**Day 4 Confidence Engine** over all 1,266 named setups: `noise` 616 · `mixed` 444 · `likely_habit` 126 · `real_habit` 80. Flags: low-precision-dominant 712, single-match concentration 674, split-half unstable 637, rare-share 603, patch drift 65. Example drift catch: Cloud9 Lotus Setup A was 29.6% of rounds on patch 10.00 and 1.4% on patch 11.00 → flagged `patch_drift`, verdict `mixed`.

**Day 5 Counter-Strat** (246 cards, teams 37, grid 32×32): **15 Self-Scout Mirror cards** (Cloud9 9 maps, Cloud9 GC 6 maps) · 1,153 gap lanes · 1,012 clear spots (all from real attacker casts). Example: Sentinels on Lotus — B site **exposure 74.8/100 (thin)**, attackers won 12/24 planted rounds, setup utility covers 5% of defence rounds; top Gap lane `lower-right approach to B site` (gap 100, coverage 3.8%, 31 planted rounds through the corridor); clear spots `poison-cloud` (vision, 7 rounds, xy 3388/2705) and `fault-line` (destroy, 6 rounds, xy 2433/−892). Packs: 246 cards + index + selfscout = **6.26 MB** committed JSON.

**Day 6 Web data extras** (`schematic.py`, `ghost_samples.py`): 13 schematic footprints (41 KB; occupancy 128² → 2-cell dilation → Gaussian σ 2.2 px → threshold 16 % of peak → island/hole cleanup → marching squares with zero-padded border → Douglas-Peucker 0.35 %) · 232 Ghost Round excerpt files / 1,591 sampled rounds / 1.54 MB (top setups only; 595 setups, 246 cards → 232 cards carry ≥1 top setup) · `pytest 69 passed`.

Caveats kept in the UI/docs: cast position ≈ placement for `placed` utility; thrown utility positions are launch points (not landing points); Gap Map traffic corridors are straight-line attacker-spawn→plant **estimates** because GRID has no wall geometry; 2025 VCT Americas tracking is 1 Hz (weighted 0.5) vs 5 Hz in 2026 GC (weighted 1.0).

See `docs/DATA_NOTES.md` for the rollback list, precision split and the Day-2–5 results.

Safety: `scripts/check_no_data_leak.sh` guards every commit (no `.zst`, `.jsonl`, `meta/`, `series.csv`, parquet, `.derive/`); `pipeline/emit.py` refuses raw rows when the web packs are written.
