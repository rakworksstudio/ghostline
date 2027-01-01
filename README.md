# GHOSTLINE

**Play their setup before they do.**
Opponent defensive-playbook reconstruction and counter-strat compiler for VALORANT coaches — built with JetBrains Junie for **Cloud9 × JetBrains: Sky's The Limit 2026** (Category 1: VAL/GC Tactical Scouting).

> **Live demo:** https://ghostline-c94.pages.dev/ · **Source:** https://github.com/rakworksstudio/ghostline
>
> Status (2027-01-01): 182-series ingest (441 games, 9,144 rounds, 17,271 setup casts, 0 mismatches vs `meta/games.csv`), map calibration on 13 maps, Ghost Round timeline builder, **Playbook** (1,266 named setups across 270 team–map defence groups), **Confidence Engine** (Wilson / split-half / concentration / precision / patch drift → 80 `real_habit` setups), **Counter-Strat Compiler + Self-Scout Mirror** (246 Scout Cards, 15 for Cloud9 / Cloud9 GC), committed packs in `web/public/packs/` (aggregate cards + data-derived schematic footprints + bounded Ghost Round demo excerpt, 8.8 MB), the **5-screen React web app** in `web/` (Playwright-verified at 1440×900 and 390×844, printable 1-page Scout Card), a **2:45 English demo video** (1080p, narration + burned-in captions), and `pytest 69 passed`. See `PLAN.md`, `web/README.md`, `pipeline/README.md`, `AI_SHOWCASE.md`.

## What it does

Coaches burn hours scrubbing VODs to learn where an opponent puts their trapwires, bots and walls. A heatmap of ability casts does not answer the question a coach actually asks: **"which setup will they run against us, how sure are we, and what do we run into it?"**

GHOSTLINE answers that in four steps:

1. **Ghost Round** — reconstructs every defensive round from GRID's official event feed plus the ability-position supplement: caster position, aim and timing of every placeable utility cast in the first 25 s of the round (median cast time is 1.5–1.7 s after freeze time ends).
2. **Playbook** — clusters those rounds per opponent and map into the small set of setups a team actually rehearses, with frequency, round count and series spread (e.g. `12/19 defensive rounds · 63% · 5 series`).
3. **Confidence engine** — every number carries its sample size, a Wilson 95% interval, split-half stability, a single-match-fluke flag and a precision weight (VCT Americas 2025 tracking is 1 Hz; Game Changers 2026 is 5 Hz). It tells you whether a habit is real or noise.
4. **Counter-Strat Compiler** — for the most likely setups: site exposure index, a gap map of the least-covered entry, clear spots, and a printable one-page **Scout Card** with an `[n=…]` tag on every claim. A **Self-Scout Mirror** runs the same engine on Cloud9 and Cloud9 GC.

## Judge quick start

1. Open the live demo: **https://ghostline-c94.pages.dev/** — free, no login, stays up through judging (until 2027-02-04 08:00 KST).
2. Watch the 2:45 demo video (1080p, English narration + burned-in captions): _public YouTube link added on submission_ — master file `ghostline-demo-en.mp4` (2:45, 46.7 MB, H.264/AAC).
3. Reproduce the data pack from scratch (GRID data is **not** committed here, by license):

```bash
# 1) clone the official starter data NEXT TO this repo (never inside it)
git clone --filter=blob:none --sparse https://github.com/cloud9esports/stl-hackathon-2026-grid-starter.git ../stl-hackathon-2026-grid-starter
cd ../stl-hackathon-2026-grid-starter && git sparse-checkout set --no-cone '/meta/*' '/val/*' '/val-ability-supplements/*'

# 2) run the pipeline (derived artifacts stay in .derive/, git-ignored)
cd ../ghostline
pip install -r pipeline/requirements.txt
export STL_DATA_DIR=../stl-hackathon-2026-grid-starter
python -m pipeline.build_derive --workers 8      # 182 series -> rounds, setup casts, verify report (~90 s)
python -m pipeline.mapcal                        # anchor-checked minimap calibration
python -m pipeline.timeline --sample 12          # Ghost Round samples
python -m pipeline.build_attack_casts --workers 4 # attacker entry/clear casts (~71 s)
python -m pipeline.playbook                      # Day-3 setup clusters (.derive/playbook.json)
python -m pipeline.counter                       # Day-5 counter-strat + Scout Cards (.derive/counter.json)
python -m pipeline.build_pack --out web/public/packs # aggregate packs (validated, aggregates only)
python -m pytest -q pipeline/tests               # 69 tests

# 3) run the web app
cd web && npm install && npm run dev      # or: npm run build && npm run preview
```

The web app reads `web/public/packs/` — `index.json`, `maps_geometry.json` (our own data-derived schematic footprints, not Riot artwork), `scout_cards/<team>/<map>.json`, `selfscout.json` and `ghost/<team>/<map>.json` (a bounded demo excerpt: ≤3 setups × ≤3 rounds per team–map, see `pipeline/ghost_samples.py`).

## Screenshots (live app, 1440×900)

| Landing — "Play their setup before they do." | Playbook · Cloud9 GC Lotus |
|---|---|
| ![Landing](docs/screenshots/01-landing-hero-1440x900.png) | ![Playbook](docs/screenshots/03-playbook-cloud9gc-lotus-1440x900.png) |
| **Ghost Round · Cloud9 GC Lotus Setup A (0–25 s playback, 5 Hz badge)** | **Counter-Strat · Gap Map (Sentinels Lotus)** |
| ![Ghost Round](docs/screenshots/04-ghost-round-cloud9gc-lotus-setup-a-1440x900.png) | ![Gap Map](docs/screenshots/05-counter-gapmap-1440x900.png) |
| **Self-Scout Mirror (Cloud9 vs Cloud9 GC)** | **Printable 1-page Scout Card** |
| ![Self-Scout](docs/screenshots/06-selfscout-1440x900.png) | ![Scout Card](docs/screenshots/07-scout-card-sheet.png) |

Mobile (390×844) captures, the full Counter-Strat page and the Scout Card PDF are in [`docs/screenshots/`](docs/screenshots/README.md).

## JetBrains tools used

| Tool | What it did |
|---|---|
| **Junie CLI** (JetBrains AI Coding Agent 26.12.2) | Used on the real build through its **BYOK route** (`--provider openai`, hard cap $1) after Junie Lite returned `403 NO_LICENSE` on 2027-01-01 (error logged verbatim in `.junie-logs/auth_probe_junielite.txt`). Four tasks — the Ghost Round timeline builder (`pipeline/timeline.py` + tests) and the map-calibration, confidence-engine and playbook-clustering test suites — for **$0.3185** total across 851,061 prompt tokens. In run 3 Junie's own test caught a real floating-point boundary bug in `wilson_interval(10, 10)[1]` and it reported it instead of hiding it. Project rules live in `.junie/` (AGENTS/playbook, data-licence rule, custom commands, a GRID `grid-valorant` skill) and are committed as evidence; real session logs are in `.junie-logs/`; the story is in [`AI_SHOWCASE.md`](AI_SHOWCASE.md). |

## Data & license

- Match data: official **GRID** starter repository for Sky's The Limit 2026 (`cloud9esports/stl-hackathon-2026-grid-starter`), © GRID eSports GmbH and Riot Games, Inc. Its license allows use **only** to build and demo this hackathon project during the hackathon, forbids redistribution, and forbids committing data files or derived extracts. This repository contains **code and aggregates only**; `.gitignore` and `scripts/check_no_data_leak.sh` enforce it.
- VALORANT and League of Legends are trademarks of Riot Games, Inc. This project is not endorsed by Riot Games.
- Our code: MIT (see `LICENSE`). That licence covers GHOSTLINE's own source code and original assets only; it does not cover GRID match data or Riot Games game assets, which are not redistributed in this repository.

## Repo layout

```
pipeline/   Python data pipeline (zstd streaming, no raw data in repo)
web/        Vite + React + TypeScript app (5 screens + printable Scout Card, hash routing, static build → dist/)
web/public/packs/  committed data: index.json, selfscout.json, scout_cards/<team>/<map>.json (aggregates),
           maps_geometry.json (data-derived schematic footprints), ghost/<team>/<map>.json (bounded demo excerpt)
docs/screenshots/  verified app screenshots (desktop 1440×900 + mobile 390×844)
docs/       rubric map, data notes, submission checklist
drafts/     Devpost text, video script, AI workflow story
.junie/     JetBrains Junie project configuration (committed as evidence)
.junie-logs/  real Junie CLI session logs (prompts, JSON results, usage, transcripts, diffs)
AI_SHOWCASE.md  Bonus: Best AI-Powered Workflow Story — Junie sessions, diffs, cost ledger
PLAN.md     build plan, rubric 1:1 mapping, timeline
```
