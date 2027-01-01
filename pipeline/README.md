# pipeline/ — GRID VALORANT → aggregate packs

Python 3.12. Reads the official GRID starter repo from `STL_DATA_DIR` (default `../stl-hackathon-2026-grid-starter`, **outside** this repo) and writes aggregates only.

## Status

- ✅ `probe_rounds.py` — working Day-0 probe (validated 2027-01-01 on series 2972936 and 2819690).
- ⏳ `ingest.py`, `rounds.py`, `setups.py`… — to be built Day 1–5 per `PLAN.md §4.2`.

## Probe

```bash
pip install -r pipeline/requirements.txt
STL_DATA_DIR=../stl-hackathon-2026-grid-starter python pipeline/probe_rounds.py 2972936 2819690
```

Output goes to `.derive/probe_{seriesId}.json` (git-ignored): rounds reconstructed, in-grid casts, defender casts, defender setup casts in the first 25 s, per-map counts, top abilities, median/p90 cast time, 5 sample rows.

What it already proves:
- round context (map, round number, side, buy value/positions, agent per player) is fully reconstructible from the feed in one streaming pass (≈1–2 s per series);
- every cast from the supplement joins to its round and gets a time offset from action start;
- real setup volume is enough for statistics: series 2972936 → 62 rounds, 137 defender setup casts (median 1.7 s after freeze time); series 2819690 → 40 rounds, 104 casts (median 1.5 s).

## Planned stages and output schema (aggregates only → `web/public/packs/*.json`)

| Stage | Input | Output (pack file) |
|---|---|---|
| `ingest` | `val/series.csv`, `meta/*` | `index.json`: teams, maps, series, patches, windows |
| `rounds` | feed | `rounds.parquet` (in `.derive/`, not committed) |
| `casts` | feed + supplement | `casts.parquet` (in `.derive/`) |
| `setups` | casts | `playbooks.json`: per (team, map) → clusters `{id, label, freq, n_rounds, n_series, members[], pieces[{agent, ability, x, y, radius}], first_seen, last_seen}` |
| `confidence` | clusters, casts | merged into `playbooks.json`: `{ci95_low, ci95_high, split_half, fluke_flag, precision_weight}`; `evidence.json`: per claim → `{series_ids[], rounds[], n}` |
| `counter` | playbooks, rasters | `counter.json`: site exposure, gap raster, clear spots |
| `selfscout` | same on Cloud9 / Cloud9 GC | `selfscout.json` |
| `build_pack` | all | writes `web/public/packs/`, prints summary, checks no raw rows leaked |

Safety: every writer goes through `pipeline/emit.py` (Day 1) which refuses to serialize per-cast rows, raw envelopes, or anything from `meta/` except whitelisted aggregates.
