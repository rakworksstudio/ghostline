# GHOSTLINE — 1:1 rubric map (Cloud9 × JetBrains: Sky's The Limit 2026, Category 1)

Official criteria (Official Rules §6, equally weighted; tie-break in this order). Stage 1 is pass/fail: theme fit + at least one JetBrains tool.

## Stage 1 — pass/fail gate

| Gate | Evidence |
|---|---|
| Category 1 theme (VAL/GC tactical scouting; utility placement & ability analysis) | Ghost Round reconstructs placeable utility placement per round; Playbook clusters setups; Counter-Strat Compiler for Cloud9 |
| At least one JetBrains tool | **Junie CLI** (JetBrains AI Coding Agent, Junie Lite) used from Day 1; `.junie/` committed as evidence; `docs/AI_WORKFLOW.md` |

## Stage 2 — the five equally weighted criteria

### 1. Technological Implementation
*How thoroughly and skillfully does the project use JetBrains tools? Does it reflect genuine effort and a working, non-trivial implementation?*

- Junie CLI as the primary build agent: `.junie/playbook.md`, `.junie/rules/data-license.md`, `.junie/commands/{verify-data,build-pack}.md`, `.junie/skills/grid-valorant/SKILL.md`; real session logs quoted in `AI_SHOWCASE.md`.
- Non-trivial engineering: streaming zstd event-sourcing (full vs partial `seriesState`, rollback `!` events, two-session files, invalid series), round-state reconstruction from structural snapshots, per-cast 3D→2D placement vectors, spatial clustering of round setups, Wilson intervals + split-half reliability, coverage raster and gap search.
- Reproducible pipeline with tests (`pytest`), smoke probe, aggregate-only pack emitter with leak guard.
- Where judges see it: repo `pipeline/`, `.junie/`, test output; video 2:35–2:55.

### 2. Design
*Does the project deliver a complete, coherent product experience, not just a technical proof of concept?*

- Complete coach flow: opponent → map → playbook → ghost round → counter → printable scout card; self-scout mirror.
- Broadcast-style dark UI, animated setup reconstruction, timeline scrub, piece toggles, evidence drawer, print stylesheet, responsive layout, designed empty/error states.
- Where judges see it: live demo, video 0:20–2:15, screenshots in README.

### 3. Potential Impact
*Does the project make a credible, specific case for solving a real problem for a real audience, and does the solution actually address that problem?*

- Problem: VOD scrubbing for opponent utility/setup tendencies takes hours; cast heatmaps do not tell a coach which setup a team rehearses or how much to trust it.
- Demonstrated on real Cloud9/Cloud9 GC and opponent series from the official GRID data (with data window shown), each claim with `n`, CI, and round evidence.
- Deliverable a coach can use today: one-page scout card; generalizes to any GRID series (same pipeline, no per-team code).
- Self-scout: Cloud9 and Cloud9 GC's own defensive tells.
- Where judges see it: video 0:00 and 1:45–2:30; `METHODOLOGY.md`.

### 4. Quality of the Idea
*How creative and novel is the concept and does the project differ from existing concepts?*

- Unit of analysis is the **round-level setup** (a combination of placements), not a single cast dot on a heatmap.
- **Confidence engine** that tells a coach whether a tendency is real (Wilson CI, split-half, single-match fluke flag, tracking-precision weight, patch drift).
- **Counter-Strat Compiler** output (site exposure, gap map, clear spots, scout card) instead of stopping at "insight".
- **Self-Scout Mirror** turns the same engine on Cloud9 itself.
- No chatbot wrapper, no generic dashboard.

### 5. Presentation
*Does the video clearly demonstrate the project working end-to-end? Does the pitch communicate what problem is solved, who it's for, and why it matters?*

- ≤3:00 public YouTube video, real screen capture only, English narration + captions, no music, no third-party marks.
- Storyboard: problem (0:00) → pick opponent/map (0:20) → ghost round (0:45) → confidence (1:20) → counter + scout card (1:45) → self-scout (2:15) → built with Junie (2:35).
- Text description, methodology and tooling explanation written in plain English matching the video.

## Bonus — Best AI-Powered Workflow Story ($1,000)

Criterion: *how clearly and completely the submission shows the team's use of JetBrains IDEs, AI Coding Agent Junie or JetBrains Air to build the project.*

- Deliverable: `AI_SHOWCASE.md` in the public repo (explicitly allowed by the rules) with: the real Junie workflow (Plan mode → tasks → review), what `.junie/` rules changed, 3 concrete problems Junie solved (with real log excerpts / commit hashes), what the human decided vs what Junie did, costs (Junie Lite = $0), limits and lessons.
- Optional extra: a short social/video version if time allows (not required).
