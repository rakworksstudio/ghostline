# Devpost submission — draft (fill final numbers/URLs on Day 10)

Category: **Category 1 (VAL/GC): VALORANT Tactical Scouting, Utility Placement & Operator Profiler**
Bonus link: `<public repo URL>/blob/main/AI_SHOWCASE.md`
Repo: `<public repo URL>` · Demo: `<live demo URL>` · Video: `<YouTube URL>`

---

## Tagline

Play their setup before they do.

## Inspiration

Every VALORANT coach knows the routine before a match: scrub hours of VOD to find where the opponent's Sentinel puts their tripwire, which bot covers which doorway, and whether their star Duelist holds the same Operator angle every round. GRID's official event data plus the ability-position supplement gives us the raw material to automate that — every ability cast with the caster's 3D position, aim and timing.

But a heatmap of cast dots is not the answer a coach needs. A coach does not ask "where do they cast?" — they ask **"which setup will they run against us, how sure are we, and what do we run into it?"** GHOSTLINE is built to answer exactly that.

## What it does

1. **Ghost Round** — reconstructs every defensive round of an opponent: the placeable utility (trips, bots, walls, info utility) placed in the opening seconds, drawn on the map with the caster's position and timing. Scrub the 0–25 s timeline and watch the setup appear.
2. **Playbook** — clusters rounds into the handful of setups a team actually rehearses, per opponent and map, with frequency, round count and series spread.
3. **Confidence engine** — every number carries its sample size, a Wilson 95% interval, split-half stability across matches, a single-match-fluke flag, tracking-precision weight (1 Hz vs 5 Hz series) and patch drift. Coaches see instantly whether a habit is real or noise.
4. **Counter-Strat Compiler** — for the most likely setups: a site exposure index, a gap map of the least-covered entry, clear spots, and a printable one-page Scout Card for the players with an `[n=…]` tag on every claim.
5. **Self-Scout Mirror** — the same engine on Cloud9 and Cloud9 GC, showing our own defensive tells.

## How we built it (summary — final text on Day 10)

- Python pipeline that streams the official GRID zstd event feeds, reconstructs round state from full-state snapshots (agents, sides, economy, positions), joins the ability-position supplement on `grid_event_id`, and extracts defender setup casts.
- Spatial setup clustering + statistical confidence + coverage raster.
- Vite + React + TypeScript front-end, SVG/Canvas map rendering, static build served via GitHub Pages.
- **JetBrains tool**: Junie CLI (JetBrains AI Coding Agent, Junie Lite) was the primary coding agent for the whole build. Project rules, a custom GRID data skill and slash commands live in `.junie/` and are committed as evidence.

## Challenges (final text on Day 10 — use real Junie log excerpts)

- GRID full states list every game played so far; the live game is `games[-1]` — using `games[0]` silently mixed game-1 agents into later games.
- Round number lives on the round actor, sides switch at halftime (rosters give only one side per game).
- Landing locations are not in the data — placement has to be inferred and labelled as an estimate.
- Map coordinate alignment between GRID centimetres and Riot minimap space needed anchor-based calibration.

## What we learned

- Coaches think in setups, not in dots.
- Statistical honesty is a feature: showing `n`, intervals and flakiness makes a scouting tool trustworthy instead of impressive.
- A coding agent is fastest when the repo tells it the data contract (`.junie/` rules + skill) — it stops re-discovering gotchas.

## What's next

- Live draft/round mode; operator tendency profiler on the same engine; more regions; export to team docs.

## Built With

python, zstandard, numpy, react, typescript, vite, svg, github-pages, jetbrains, junie

---

## Methodology write-up (short)

**Problem.** Category 1 asks for an automated tactical scouting tool that reduces manual VOD review by visualizing opponent utility placement, and that shows the evidence behind every tendency.

**Method.**
1. **Round reconstruction.** For every series in scope we stream the GRID feed once: `round-started-freezetime` and `round-ended-freezetime` full states give map, round number, team sides, agents, positions and post-buy value; `team-won-round` and `player-completed-plantBomb` give outcome and site context. Partial states are only merged, never treated as deletions. Invalid series (`session_valid=false`) and rolled-back game starts are excluded.
2. **Setup extraction.** Ability casts join the supplement on grid event id. A *setup cast* is a defender-side cast of placeable/setup utility within 25 s of action start (the data shows a median 1.5–1.7 s). We use the supplement's interpolated caster position and aim; grounded/adjacent utility is drawn at the cast point, thrown utility is shown as an estimate with an uncertainty ring.
3. **Playbook clustering.** Each defensive round becomes a set of (agent, ability, location) pieces. Rounds are grouped by spatial agreement (tolerance 2.5 m, Jaccard similarity ≥ θ) per opponent and map, yielding the recurring setups with frequency, round list and series spread.
4. **Confidence.** Frequency with a Wilson 95% interval; split-half reliability across the chronological halves of the sample; a fluke flag when one series dominates; precision weight separating 1 Hz (VCT Americas 2025) from 5 Hz (Game Changers 2026) tracking; patch/agent drift.
5. **Counter-strat.** Setups are weighted by their probability and summed into a coverage raster; the least-covered entry gives the gap map; site exposure, clear spots and a printable scout card follow. The same engine runs on Cloud9 / Cloud9 GC data for self-scouting.

**Limitations (stated in the product).** Sample sizes per opponent/map are modest — that is why every claim carries n and an interval. Cast position is a proxy for placement for thrown utility. Cloud9's VCT Americas data covers 2025; Game Changers data covers 2026.

## Tooling explanation (which JetBrains tools did what)

| Tool | Role |
|---|---|
| **Junie CLI** (JetBrains AI Coding Agent, Junie Lite, free tier) | Primary coding agent: read the GRID data contract, wrote and reviewed the pipeline modules, statistics, tests, the React/TypeScript UI and the docs; project instructions in `.junie/` (playbook, rules, custom commands `/verify-data`, `/build-pack`, GRID VALORANT skill) steer its work. |
| (planned evidence) | `.junie/` committed; `AI_SHOWCASE.md` with real session excerpts and commit hashes; `docs/AI_WORKFLOW.md`. |
