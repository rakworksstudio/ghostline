---
name: grid-valorant
description: Read and process the Sky's The Limit 2026 GRID VALORANT event feed and ability-position supplement safely (round reconstruction, ability casts, setup utility, license rules). Use whenever a task touches STL_DATA_DIR, events_*_grid.jsonl.zst, val-ability-supplements, meta/rosters.csv or meta/games.csv.
---

# GRID VALORANT data skill (Sky's The Limit 2026)

Source of truth for schemas: `STL_DATA_DIR/README.md`, `AGENTS.md`, `val-ability-supplements/README.md` in the data repo (never copy them into this repo).

## Files

- `val/series.csv` — index: `series_id,event,stage,scheduled_start,teams,file,ability_supplement`.
- `val/events_{seriesId}_grid.jsonl.zst` — envelopes `{id, occurredAt, seriesId, sequenceNumber, events[]}`; each event `{id, type, actor, action, target, seriesState, seriesStateDelta, includesFullState}`.
- `val-ability-supplements/{seriesId}.jsonl.zst` — one cast per line: `series_id, game_id, grid_event_id, in_grid, occurred_at, player_id, ability, slot, charges_consumed, frame_before, frame_after, interpolated{weight,position,view,velocity}, quality`.
- `meta/rosters.csv` — per game: `series_id, game_id, game_number, team_id, team_name, side, player_id, player_name, character_id, character_name, session`.

## Reconstruction recipe (what `pipeline/probe_rounds.py` does)

1. Stream the feed once. On `round-started-freezetime` with `includesFullState`:
   - `g = event["seriesState"]["games"][-1]` (the live game — NOT `games[0]`),
   - `round_no = event["actor"]["state"]["sequenceNumber"]`,
   - from `g["teams"]`: side, and per player `character`, current position; store `player -> side`.
2. On `round-ended-freezetime` (full): `action_start = envelope["occurredAt"]`; team `money` + `loadoutValue` are post-buy → economy class.
3. On `team-won-round`: `actor.id` is the winner team id. On `player-completed-plantBomb`: `actor.state.game.position` (site clusters).
4. On `player-used-ability` (partial, `seriesStateDelta.games[0].id` = live game): map `event["id"] -> (game, round)`.
5. Stream the supplement; keep `in_grid and grid_event_id in map`; `t = occurred_at - action_start`; use `interpolated.position/view` (fall back to the nearest frame when `quality` is `gap_exceeded`); keep `quality`.
6. Setup casts = caster on `defender` in that round, `ability in SETUP_UTIL`, `0 <= t <= 25`.

## Gotchas (cost us a real bug on Day 0)

- `games[0]` is the FIRST game of the series in later games' full states → wrong characters/rounds.
- Round number is on the round actor; `g["sequenceNumber"]` is the game number.
- Sides switch at halftime: use the round full state, not `meta/rosters.csv`.
- 1 Hz tracking in VCT Americas 2025 (low precision) vs 5 Hz elsewhere; `quality` flags.
- Three files contain two feed sessions; `sequenceNumber` restarts. `session_valid=false` series must be excluded from results.
- Abandoned/replayed maps: drop events for rolled-back game ids (`series-!started-game`).
- `occurred_at`/`occurredAt` are UTC.

## Never

- Write raw rows into the repo; only `.derive/` (git-ignored) or aggregate packs in `web/public/packs/`.
- Read a whole feed into memory (uncompressed can reach ~1 GB per match); stream with `zstandard.open(path, "rt")`.
