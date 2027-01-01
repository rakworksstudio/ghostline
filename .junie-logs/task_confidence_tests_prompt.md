Write `pipeline/tests/test_confidence.py` — pytest unit tests for `pipeline/confidence.py` (the GHOSTLINE Day-4 Confidence Engine).

Read first: `pipeline/confidence.py`, `pipeline/tests/test_pipeline.py` (for the repo-root `sys.path` pattern), `AGENTS.md`.

Cover:
1. `wilson_interval(k, n)`:
   - `wilson_interval(5, 10)` is approximately `(0.2366, 0.7634)` (allow ±0.01);
   - `wilson_interval(0, 0) == (0.0, 1.0)`; `wilson_interval(10, 10)[1] == 1.0`; `wilson_interval(0, 10)[0] == 0.0`;
   - bounds stay within `[0, 1]` and the interval gets narrower as `n` grows at a fixed share.
2. `two_proportion_z(k1, n1, k2, n2)`: equal proportions → `abs(z) < 1e-9` and `p_value == 1.0`; clearly different proportions (e.g. 9/10 vs 1/10) → `abs(z) > 1.96` and `p_value < 0.05`.
3. `effective_sample_size`: all weights 1.0 → equals `n`; mixed weights (e.g. [1, 1, 0.5, 0.5]) → `< n` and equal to `sum(w)**2 / sum(w**2)`; empty → 0.0.
4. `assess(observations)` with small synthetic observation dicts (`hit`, `series_id`, `game_id`, `patch`, `precision`, `order`):
   - **strong habit**: 20 observations, 14 hits spread over 4 series, hits in both halves, one patch, all `high-5hz` → `verdict == "real_habit"`, `is_habit is True`, `share == 0.7`, `wilson95[0] > 0.4`, `split_half["status"] == "stable"`, `answer` starts with `"Real habit"`;
   - **noise**: 3 observations → `verdict == "noise"`, `"small_sample"` in `flags`; empty list → `verdict == "no_data"`, `n == 0`;
   - **single-match concentration**: all hits come from series `"s1"` while other series only have misses → `concentration["warning"] is True`, `"single_match_concentration"` in `flags`, `verdict == "mixed"`;
   - **split-half unstable**: all hits in the first half, all misses in the second half → `split_half["status"] == "unstable"`, `"split_half_unstable"` in `flags`;
   - **precision weighting**: 10 observations (6 hits). All `high-5hz` → `precision_weighted_share == share` and `effective_n == n`. A mixed set with mostly `low-1hz` → weighted share differs from the raw share as the weights imply, `effective_n < n`, and `precision["warning"] is True` when more than half the rounds are `low-1hz`;
   - **patch drift**: patch `"10.00"` has 5/5 hits and patch `"11.00"` has 0/5 hits → `patch["drift"] is True` and `"patch_drift"` in `flags`;
   - **order**: pass observations with `order` values out of sequence so that sorting changes which hits fall in each half (e.g. order 2..20 on hits and 1 on a miss) → `split_half` must reflect the sorted order, not the input order;
   - **determinism**: calling `assess` twice on the same observations returns equal dicts.

Done means:
- `STL_DATA_DIR=../stl-hackathon-2026-grid-starter python3 -m pytest -q pipeline/tests` green (all existing tests must still pass),
- `bash scripts/check_no_data_leak.sh` prints nothing,
- only create `pipeline/tests/test_confidence.py`; do not modify any other file, do not commit, do not push. Python 3.12 + stdlib only (pytest is installed).
