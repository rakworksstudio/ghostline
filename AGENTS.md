# AGENTS.md — GHOSTLINE (Cloud9 × JetBrains Sky's The Limit 2026)

Guidance for AI coding agents (Junie CLI reads this file, together with `.junie/playbook.md` and `.junie/rules/*.md`).

## What this project is

GHOSTLINE turns official GRID VALORANT match data into an opponent defensive-playbook reconstruction and counter-strat compiler (Category 1: VAL/GC Tactical Scouting). See `PLAN.md` for the full brief, rubric mapping and timeline.

## Hard rules (never break)

1. **Never put GRID data in this repository.** No `.zst`, `.jsonl`, `meta/*.csv`, `series.csv`, parquet, sqlite, duckdb, decompressed copies, or caches built from the data. The data repo lives at `../stl-hackathon-2026-grid-starter` and is referenced only through `STL_DATA_DIR`. Before any commit, run `scripts/check_no_data_leak.sh` (it wraps `git diff --cached --name-only`). Only **aggregates** (counts, cluster centroids, frequencies, intervals, rasters) may be written to `web/public/packs/` — plus the single bounded demo excerpt `ghost/<slug>/<map>.json` (licence §4(b); written only through `emit.write_ghost_excerpt`, capped at 3 setups × 3 rounds per team–map).
2. **Never edit `PLAN.md` decisions without a new dated entry.** The plan is the contract with the user.
3. **English for everything that reaches judges**: README, docs submitted, UI copy, video captions, commit messages. Internal Korean notes stay in `PLAN.md`.
4. **No secrets, no logins.** Never store tokens, keys, cookies or credentials in the repo.
5. **No fabricated numbers.** Every statistic shown in the product must come from `pipeline/` output and carry its sample size. If something is an estimate (e.g. a thrown utility's landing point), label it as an estimate and show its uncertainty.

## Data contract (verified 2027-01-01 — keep it true)

- Feed: `{game}/events_{seriesId}_grid.jsonl.zst`, zstd JSON Lines, one envelope per line, `events[]` inside. Supplement: `val-ability-supplements/{seriesId}.jsonl.zst`, one ability cast per line, join on `grid_event_id == events[].id`.
- A full series state lists **every game played so far in the series** — the live game is `seriesState.games[-1]`, not `games[0]`.
- The round number is on the round actor: `actor.state.sequenceNumber` of a `round-started-freezetime` event — not the game's `sequenceNumber`.
- Team side changes at halftime. `meta/rosters.csv` has one `side` per game; per-round side must come from the `round-started-freezetime` full state.
- Round context (map, side, buy value, agents, positions) comes from the `round-started-freezetime` and `round-ended-freezetime` full states. Action starts at `round-ended-freezetime`.
- VCT Americas 2025 series (including all Cloud9 2025 matches) have 1 Hz movement samples → lower precision; Game Changers NA 2026 is 5 Hz. Keep `quality` and a precision weight.
- Exclude `session_valid=false` series results and handle the 3 two-session files (VAL 2855006, 2890336; LoL 2885343).
- Setup window definition: defender side, placeable/setup utility (see `pipeline/probe_rounds.py` `SETUP_UTIL`), `0 <= t <= 25 s` after action start. Median cast time is 1.5–1.7 s; p90 ≈ 18–19 s.
- Map alignment: GRID centimetre coordinates are NOT Riot world coordinates; the valorant-api multipliers do not apply directly. Use anchor-based affine calibration (plant clusters = sites, freeze-time spawns), or the data-derived density outline fallback.

## Working style

- Small, tested changes. `pytest` must stay green; `python pipeline/probe_rounds.py <series_id>` is the smoke test (≈1–2 s per series).
- Read data by streaming (`zstandard.open(path, "rt")`). Never load a whole feed into memory. Python in this sandbox is 3.12 (`import zstandard as zstd`; there is no `compression.zstd`).
- Write derived artifacts to `.derive/` (git-ignored). Pack output goes to `web/public/packs/`.
- When a claim goes into the UI or docs, cite `pipeline/` function + file that produced it.
