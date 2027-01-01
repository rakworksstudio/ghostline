Write `pipeline/tests/test_mapcal.py` — pytest unit + integration tests for `pipeline/mapcal.py`.

Read first: `pipeline/mapcal.py`, `pipeline/tests/test_pipeline.py` (for the repo-root sys.path pattern), `AGENTS.md`.

Cover:
1. `uv_swapped(meta, x, y)` and `uv_unswapped(meta, x, y)` with a small hand-made meta dict (check the axis swap explicitly: u uses world y, v uses world x).
2. `_kmeans(points, k)`: separates two obvious clusters, returns None when fewer points than k.
3. `calibrate_map(map_name, rounds, casts, meta)` on a synthetic mini map:
   - meta: x_multiplier 0.001, y_multiplier -0.001, x_scalar_to_add 0.5, y_scalar_to_add 0.5, callouts: Defender Side/Spawn, Attacker Side/Spawn, A/Site, B/Site (API world coordinates), display_name/uuid/icon_url keys.
   - rounds: a few rounds whose defender players sit near the defender spawn, attackers near the attacker spawn, plants near sites A and B; casts near mid.
   - assert: method == "api-swapped", status == "ok", candidates["api-swapped"]["in_bounds_fraction"] == 1.0, anchors matched (spawns defender/attacker and sites A/B present), anchor residuals small (e.g. < 500 cm), candidates["api-xy"]["accepted"] is False.
   - also check the `meta=None` fallback returns method "schematic-bounds" / status "fallback".
4. `_affine_fit(anchors, meta)`: `available` is False with fewer than 3 anchors, True with >= 3 anchors and a 2x2 matrix + offset.
5. Integration test (skip when `.derive/calibration.json` is missing, use `pipeline.common.derive_dir()`): every map in the file has `method == "api-swapped"` and `candidates["api-swapped"]["in_bounds_fraction"] >= 0.99`; and `uv_swapped` with the stored `uv` constants of `ascent` maps a known point to the same value as `to_uv`.

Done means:
- `STL_DATA_DIR=../stl-hackathon-2026-grid-starter python3 -m pytest -q pipeline/tests` green (22 existing tests must still pass),
- `bash scripts/check_no_data_leak.sh` prints nothing,
- only create `pipeline/tests/test_mapcal.py`; do not modify any other file, do not commit, do not push.
