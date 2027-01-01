# Data notes — GRID starter repo for Sky's The Limit 2026

Verified 2027-01-01 against `github.com/cloud9esports/stl-hackathon-2026-grid-starter` (README, AGENTS.md, `val-ability-supplements/README.md`, `meta/*`, and two series files).

## Access

- Public GitHub repo, no signup, no API key, no Cloud9/GRID account. `git clone` (1.4 GB) or sparse checkout.
- First download gotcha in this sandbox: `git sparse-checkout set` (cone mode) only accepts directories → use `--no-cone` with file patterns for `meta/*`, `val/series.csv`, etc.

## Size and coverage

| Slice | Series | Games | Window |
|---|---:|---:|---|
| VALORANT (all) | 857 | 2,081 | 2025-01-16 → 2026-09-02 |
| — ability supplement files | 856 | — | one per series except invalid 2855902 |
| — VCT Americas 2025 (Kickoff 22 / Stage 1 42 / Stage 2 42) | 106 | 265 | 2025-01-16 → 2025-08-31 |
| — VALORANT Masters Toronto 2025 | 24 | 59 | 2025-06-07 → 2025-06-22 |
| — Game Changers NA (all) | 189 | 464 | 2025-04-14 → 2026-09-02 |
| — Game Changers NA 2026 (Kickoff 14 / Split 1 59 / Split 2 9) | 82 | 196 | 2026-02-20 → 2026-09-02 |
| — Game Changers (all regions) | 727 | 1,757 | 2025-02-09 → 2026-09-02 |
| League of Legends (all) | 745 | 1,741 | 2025-01-15 → 2026-10-12 |

Cloud9 entities:
- VAL `Cloud9` (team_id `79`): **19 series / 45 games**, VCT Americas 2025 only (2025-01-18 → 2025-08-30).
- VAL `Cloud9 GC` (team_id `3429`): **9 series / 21 games**, Game Changers NA – Split 2 2026 (2026-07-13 → 2026-09-02).
- LoL `Cloud9 Kia`: 142 games (out of scope for Category 1).

VCT Americas 2025 teams (opponent pool): Sentinels (22 series), G2 Esports (23), NRG (19), MIBR (20), 100 Thieves (19), KRÜ Visa (18), Leviatán Esports (16), FURIA (13), LOUD (14), Evil Geniuses (17), 2GAME eSports (12), Cloud9 (19).
GC NA Split 2 2026 (Cloud9 GC's event): Cloud9 GC 9 series; opponents ROSO GC, FlyQuest Red, The Spiders, :3, Revitalize GC, Los Chudeles, SEN Otters, SwimTrek Blue, HIMMERS (1 series each in that event; the wider GC NA 2026 pool has 82 series).

Maps seen with Cloud9 games: lotus 20, haven 12, pearl 8, ascent 4, icebox 4, fracture 3, abyss 3, split 3, corrode 3, summit 3, bind 2, sunset 1 (66 games).

## License rules (must-follow)

- Build/demo/submit during the hackathon only. No redistribution, no mirroring, no sharing outside the team, no commercial/betting use, no other projects after the hackathon.
- **Never commit** data files or derived extracts (`.zst`, `.jsonl`, `meta/`, `series.csv`, parquet/sqlite/duckdb, caches). Even a private repo counts as redistribution risk; git history keeps files.
- OK to commit: code, charts, screenshots, **aggregate results**. Small excerpts only to demonstrate to judges.
- Clone outside the project (`../stl-hackathon-2026-grid-starter`), point code at `STL_DATA_DIR`.
- After the hackathon: stop using the data (copies need not be deleted unless Cloud9 asks in writing).

## Schema facts

- Feed: zstd JSON Lines; each line one envelope `{id, correlationId, occurredAt, seriesId, sequenceNumber, events[]}`.
- Event: `{id, type, actor, action, target, seriesState, seriesStateDelta, includesFullState}`; `type == "{actor.type}-{action}-{target.type}"`.
- `includesFullState: true` events are the only complete snapshots; partial ones touch only changed fields; removals are explicit `!` events (e.g. `series-!started-game`).
- Supplement row: `series_id, game_id, grid_event_id, in_grid, occurred_at, player_id, ability, slot (ABILITY_1/ABILITY_2/GRENADE/ULTIMATE/PASSIVE), charges_consumed, frame_before, frame_after, interpolated{weight, position{x,y,z}, view{x,y,z}, velocity}, quality (ok | gap_exceeded | missing_after | missing_before | missing_both)`.
- Joins: `grid_event_id == events[].id`; `occurred_at == occurredAt`; player/game ids are GRID ids (strings).
- Positions: centimetres, x/y like GRID, z up. `map.bounds` gives playable min/max.

## Gotchas found the hard way (2027-01-01)

1. **`seriesState.games[]` is cumulative.** In game 2/3 full states, `games[0]` is game 1. The live game is `games[-1]`. Using `games[0]` silently mixes game-1 agents/rounds into later games (symptom in the probe: "harbor used dark-cover", only 21 rounds reconstructed for a 3-map series).
2. **Round number** = `actor.state.sequenceNumber` on the `round-started-freezetime` event (the game's own `sequenceNumber` is the game number, 1/2/3).
3. **Sides switch at halftime.** `meta/rosters.csv` stores one `side` per game (starting side) — the per-round side must come from the round full state.
4. **Precision differs by event.** VCT Americas 2025 (all Cloud9 2025 series) has 1 Hz movement samples; Game Changers NA 2026 is 5 Hz. `quality` thresholds loosen to 1200 ms for 1 Hz series. Weight or flag accordingly.
5. **Three files hold two feed sessions** (VAL 2855006, 2890336; LoL 2885343) — `sequenceNumber` restarts, second session starts with empty `games`.
6. **58 series end `valid: false`** (40 VAL) → check `meta/games.csv` `session_valid` before counting results.
7. **Abandoned/replayed maps** keep events that are rolled back by `series-!started-game` — drop events of rolled-back game ids.
8. **`lane`-style partial state traps:** `player-used-ability` actor state gives only 2D position and can lag metres → use the supplement `interpolated` position/view (skip `gap_exceeded` interpolation, use nearest frame).
9. **Landing locations are not provided** by GRID. Placement must be inferred: cast position ≈ placement for grounded/adjacent utility; thrown utility needs a throw model (direction = view vector) and must be shown as an estimate with uncertainty.

## Verified probe numbers (series 2972936 and 2819690)

| Series | Event | Maps | Rounds | In-grid casts | Defender casts | Defender setup casts ≤25 s | Median / p90 cast time |
|---|---|---:|---:|---:|---:|---:|---|
| 2972936 (HIMMERS vs Cloud9 GC) | GC NA Split 2 2026 Playoffs | abyss 21, lotus 20, ascent 21 | 62 | 1,976 | 959 | 137 | 1.7 s / 18.2 s |
| 2819690 (Sentinels vs Cloud9) | VCT Americas Stage 2 2025 | haven 22, lotus 18 | 40 | 1,385 | 687 | 104 | 1.5 s / 19.2 s |

Per-series processing time: 0.9–1.8 s (single streaming pass) on 4 vCPU / Python 3.12 + zstandard. Full 188-series pool ≈ 5–6 min.

Observed setup abilities (defenders, first 25 s): omen `dark-cover`, sova `recon-bolt`/`owl-drone`, fade `haunt`, harbor `cove`/`high-tide`, sage `barrier-orb`, vyse `arc-rose`/`shear`/`razorvine`, killjoy `nanoswarm`/`turret`/`alarmbot`. Cypher (`trapwire`, `cyber-cage`, `spycam`) and Chamber (`trademark`) appear in 1,262 / 457 games dataset-wide but not in these two series — Day 1 pool covers them.

## Map art / coordinate alignment (open task, Day 2)

- valorant-api.com lists all 12 data maps (incl. 2026 maps `corrode`, `summit`) with display icons and Riot's linear multipliers.
- Direct application of Riot's multipliers to GRID coordinates fails (lotus u 0.87–1.10, ascent v 1.05–1.12) → frames differ (origin/scale). Plan: fit an affine transform per map from anchors — bomb-plant clusters = A/B sites, freeze-time player clusters = spawns — and verify visually with plant overlays.
- Fallback if calibration does not converge in the Day 2 timebox: render a data-derived schematic (density outline of player positions from round starts, damage and ability events). Original artwork, no Riot assets, no IP risk.

## Day 1–2 verified results (2027-01-01, `pipeline.build_derive` + `pipeline.mapcal`)

Pool fetched: **188 series** = VCT Americas 2025 (Kickoff 22 + Stage 1 42 + Stage 2 42 = 106)
+ Game Changers NA 2026 (Kickoff 14 + Split 1 59 + Split 2 9 = 82), sparse checkout of
`val/events_*` + `val-ability-supplements/*` (849 MB data repo). 6 series have
`session_valid=false` in `meta/games.csv` (2888824, 2888825, 2888834, 2888835, 2934532,
2934546; 20 game rows) → excluded, leaving **182 valid series / 441 games**.
No multi-session series in the pool (`session == 1` everywhere).

| Metric | Value |
|---|---:|
| Valid series processed | 182 |
| Games | 441 |
| Rounds reconstructed (= meta score sum `rounds_expected` 9,144) | **9,144** |
| Rounds with `action_start` / winner | 9,144 / 9,144 |
| Rounds with bomb plant | 6,248 |
| Rounds with ≥1 defender setup cast (≤25 s) | 7,707 |
| Defender setup casts (0–25 s, `SETUP_UTIL`) | **17,271** (placed 10,995 · thrown 6,276) |
| Cast quality | ok 17,264 · gap_exceeded 7 (resolved to nearest frame) |
| Precision class | 94 series low-1 Hz (9,272 casts) · 88 series high-5 Hz (7,999 casts) |
| Setup cast time | median 2.96 s · p90 19.52 s · max 24.99 s |
| Validation vs `meta/games.csv` | **0 issues** (round counts, winners, maps, game numbers) |
| Wall time | 87 s with 8 workers (182 feeds + 182 supplements, streaming) |

Per-map rounds / setup casts: lotus 1,600/3,633 · haven 1,601/4,066 · split 1,233/1,686 ·
pearl 1,009/1,194 · ascent 786/2,189 · bind 606/367 · icebox 505/975 · fracture 455/284 ·
corrode 395/978 · sunset 318/958 · breeze 303/368 · abyss 268/427 · summit 65/146.

**Void rounds (2).** Series 2819676 g1 r13 (`2025-07-18T21:49:20Z`) and 2819687 g2 r12
(`2025-07-28T01:02:01Z`): `round-started-freezetime` + `round-ended-freezetime` exist but
no `team-won-round` ever arrives; the game moves straight to `game-ended-round` and the
next round number (a technical restart). `rounds.py` reports such rounds under
`void_rounds` and keeps them out of round counts — with them, both games would be 1 round
over the meta score.

**Rollbacks in the pool** (handled by `rounds.SeriesReconstructor`): `series-!started-game`
8, `round-!started-freezetime` 35, `game-!started-round` 35, `game-!ended-round` 17,
`team-!won-round` 17, `round-!ended-freezetime` 17, `player-!used-ability` 789 (reverted
via `revertedEventId`), `player-!completed-plantBomb` 10, `grid-!invalidated-series` 3.
Affected series: 2748744, 2775953, 2819690, 2843068, 2888828, 2934525, 2934533, 2934546,
2934571, 2934575, 2972904.

### Map alignment — solved (swap the world axes)

The valorant-api multiplier formula uses **world Y for image u** and **world X for image v**:

```
u = world_y * xMultiplier + xScalarToAdd
v = world_x * yMultiplier + yScalarToAdd
```

Applying the multipliers without that swap (x→u, y→v) puts 50–100 % of freeze-time
positions outside the minimap for 9 of 13 maps (that was the Day-0 "unresolved" finding).
With the swap, **100 %** of freeze-time positions, plants and setup-cast origins land in
[0, 1] on all 13 maps, and GRID-derived anchors (defender/attacker spawn centroids,
k-means plant clusters matched to API site callouts) have median residuals 0.2–1.6 m.
Three maps are flagged `check` because individual API callout locations are off by
>15 m (breeze defender spawn 27 m, summit attacker spawn 60 m, sunset defender 27 m /
site B) — the transform itself is right (contact sheet inspected visually:
`.derive/mapimg/contact_sheet.png`, 13 maps).

`pipeline.mapcal` writes `.derive/calibration.json` (per map: `uv` constants, anchors,
candidate metrics for swapped / unswapped / anchor-affine fit, in-bounds fractions).
`pipeline.timeline` turns a round into a Ghost Round timeline JSON (`standing`, 0–25 s
`casts` with aim vector + UV, `plant` with site); `--sample N` writes samples to
`.derive/ghost_rounds/`.
