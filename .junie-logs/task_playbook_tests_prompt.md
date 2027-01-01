Write `pipeline/tests/test_playbook.py` — pytest unit + integration tests for `pipeline/playbook.py` (the GHOSTLINE Day-3 setup clustering Playbook).

Read first: `pipeline/playbook.py`, `pipeline/confidence.py`, `pipeline/tests/test_timeline.py` (conventions, repo-root `sys.path` pattern), `AGENTS.md`.

Cover:
1. `character_role`: cypher → sentinel, omen → controller, sova → initiator, jett → duelist, unknown character → "unknown".
2. `uv_tolerance(map_meta)`: with uv multipliers `x_multiplier=1e-4`, `y_multiplier=-2e-4` returns `(0.025, 0.05)` (TOLERANCE_CM 250); empty/missing uv returns `(0.02, 0.02)`.
3. `items_from_casts(casts, team_id, map_meta)`: filter by team, compute `u = y*x_multiplier + x_scalar_to_add`, `v = x*y_multiplier + y_scalar_to_add`, attach role/character, sorted by t. Use a synthetic calibration map.
4. `similarity(a, b, tol_u, tol_v)`:
   - identical signatures → `similarity == 1.0` and `matched == len(items)`;
   - a piece moved outside the UV tolerance reduces the score (matched drops);
   - different abilities → 0;
   - role term: same item geometry but different `role` values (e.g. "sentinel" vs "controller") → `utility_jaccard == 1.0`, `role_jaccard == 0.0`, `similarity == 0.85` (ROLE_WEIGHT 0.15);
   - empty vs empty → 0.0.
5. `cluster_signatures(items_by_round, tol_u, tol_v)`: 3 identical signatures + 1 clearly different → 2 clusters, sizes [3, 1], cluster with the 3 identical first; calling it twice returns the same result (deterministic). Check that a signature within tolerance but below SIM_THRESHOLD (0.40) is not merged.
6. `build_group(...)` on a synthetic `(team, map)` with a tiny calibration (uv + site anchors A/B), 3 defence rounds (2 with near-identical casts, 1 with a completely different cast, maybe 1 round with no cast), `game_meta` mapping each game_id to `{"event": "...", "patch": "10.00"}`, `casts_by_round` keyed by `dataset.round_key`.
   - assert `defense_rounds`, `rounds_with_setup`, `no_setup_rounds`, `precision_mix` counts;
   - the recurring pair becomes `Setup A` with `n == 2`, `frequency == 2/3`, `series_spread` matches distinct series, items non-empty, `confidence` has `verdict` and `wilson95`;
   - singletons land in `unclustered` (`n == 1`) and `named_rounds == 2`; names follow `Setup A`, `Setup B`, ... order.
7. `get_group(playbook, team, map)` finds a group by team id or team name; returns None for a missing map.
8. Integration test (`pytest.mark.skipif` when `.derive/rounds.jsonl.gz` or `.derive/calibration.json` is missing — use `pipeline.common.derive_dir()`):
   - `build_playbook(team_ids=["79"], maps=["lotus"])` and `build_playbook(team_ids=["3429"], maps=["lotus"])` both produce a Cloud9 / Cloud9 GC group with `defense_rounds > 0` and at least one named cluster;
   - cluster names are `Setup A`, `Setup B`, ... in order; each named cluster has `n >= 2`; `sum(c["n"]) == named_rounds`; `named_share_of_setup_rounds <= 1.0`;
   - the result is deterministic: calling the filtered `build_playbook` twice gives equal `teams` trees.

Done means:
- `STL_DATA_DIR=../stl-hackathon-2026-grid-starter python3 -m pytest -q pipeline/tests` green (all existing tests must still pass),
- `bash scripts/check_no_data_leak.sh` prints nothing,
- only create `pipeline/tests/test_playbook.py`; do not modify any other file, do not commit, do not push. Python 3.12 + stdlib only (pytest is installed).
