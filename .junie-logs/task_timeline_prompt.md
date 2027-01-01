Create `pipeline/timeline.py` (the GHOSTLINE "Ghost Round" timeline builder) and `pipeline/tests/test_timeline.py`.

Read first: AGENTS.md, .junie/playbook.md, pipeline/common.py, pipeline/rounds.py, pipeline/casts.py, pipeline/mapcal.py. `.derive/rounds.jsonl.gz`, `.derive/setup_casts.jsonl.gz` and `.derive/calibration.json` already exist (git-ignored; never commit them or copy data rows into repo files).

## What a Ghost Round timeline is
One defensive round reconstructed as a 0-25 s timeline after freeze time ends: where each player stood at freeze time, every defender setup cast (0 <= t <= SETUP_WINDOW_S) sorted by time with world coordinates + map UV + aim vector, and the bomb plant (if any).

## Required API in pipeline/timeline.py
1. `build_timeline(round_rec: dict, casts: list[dict], calibration: dict) -> dict`
   - `round_rec`: one round record from `.derive/rounds.jsonl.gz` (keys: series_id, game_id, game_number, round, map, started_at, action_start, teams{tid:{name,side,loadout}}, players{pid:{name,team,character,side,x,y}}, plant{x,y,player_id}|None).
   - `casts`: the setup casts of that same round (same series_id/game_id/round; keys t, player_id, name, character, team_id, team_name, ability, kind, slot, x, y, vx, vy, vz, quality, position_source, precision).
   - `calibration`: parsed `.derive/calibration.json`; the map entry is `calibration["maps"][map]` and its `uv` dict has x_multiplier, y_multiplier, x_scalar_to_add, y_scalar_to_add. Transform: `u = y*x_multiplier + x_scalar_to_add`, `v = x*y_multiplier + y_scalar_to_add`. Round u,v to 4 decimals.
   - Return a JSON-serialisable dict with keys:
     - series_id, game_id, game_number, round, map, started_at, action_start, window_s (common.SETUP_WINDOW_S), duration_s (common.SETUP_WINDOW_S)
     - teams: {team_id: {"name", "side", "loadout"}}
     - standing: list over round_rec["players"], sorted by (side, name): {"player_id", "name", "team", "character", "side", "x", "y", "u", "v"}
     - casts: only casts with 0 <= t <= common.SETUP_WINDOW_S, sorted by (t, player_id): {"t", "player_id", "name", "team" (team_name), "character", "ability", "kind", "slot", "x", "y", "u", "v", "aim": {"x": vx, "y": vy, "z": vz}, "quality", "position_source", "precision"}
     - plant: None, or {"x", "y", "u", "v", "site"}: site is the API site anchor in `calibration["maps"][map]["anchors"]["sites"]` whose "uv" is nearest to the plant uv (or None if the map has no site anchors)
     - counts: {"standing": int, "setup_casts": int, "placed": int, "thrown": int}
2. Data loading: `load_derive(derive_dir=None) -> tuple[list[dict], list[dict], dict]` reading `.derive/rounds.jsonl.gz`, `.derive/setup_casts.jsonl.gz`, `.derive/calibration.json` (use `pipeline.common.derive_dir()`; use gzip + json; skip nothing). Also `timeline_for(series_id, game, round_no, derive_dir=None) -> dict` where `game` matches either the game_number (int) or the game_id (exact string or prefix).
3. CLI (`python -m pipeline.timeline ...`):
   - `--series <sid> --game <number or id> --round <n> [--out <path>]`: build one timeline, print one summary line (series, game, round, map, standing n, setup casts n), write JSON to --out if given.
   - `--sample N [--out-dir <dir>]`: pick up to N rounds that have >= 2 setup casts, preferring different maps, and write `<dir>/ghost_round_<series>_g<game_number>_r<round>.json` plus `<dir>/index.json` (list of {file, series_id, game_id, game_number, round, map, setup_casts}). Default out-dir: `<derive>/ghost_rounds`.
4. Module docstring: 2-3 lines explaining the Ghost Round timeline concept.

## Tests in pipeline/tests/test_timeline.py
- Import via `from pipeline import timeline` (see how pipeline/tests/test_pipeline.py puts the repo root on sys.path).
- Unit test with a small synthetic round_rec + casts + calibration: checks standing sorted, casts filtered to 0..25 s and sorted by t, uv formula, aim mapping, plant site matching, counts.
- Integration test (pytest.mark.skipif when `.derive/rounds.jsonl.gz` is missing): find one round of series 2972936 that has >= 2 setup casts, build its timeline and assert: 10 standing entries, every cast has 0 <= t <= 25 and 0 <= u,v <= 1, casts sorted by t.

## Done means
- `STL_DATA_DIR=../stl-hackathon-2026-grid-starter python3 -m pytest -q pipeline/tests` is green (all existing tests must still pass).
- `bash scripts/check_no_data_leak.sh` prints nothing.
- Do NOT modify any file other than pipeline/timeline.py and pipeline/tests/test_timeline.py. Do not commit, do not push. Python 3.12 + stdlib + numpy only.
