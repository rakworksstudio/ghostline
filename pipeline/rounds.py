"""Event-sourced round reconstruction for one GRID VALORANT series feed.

One streaming pass over ``val/events_{seriesId}_grid.jsonl.zst``. The feed is a
state-delta log:

* ``includesFullState`` events carry the complete series state in
  ``seriesState``;
* partial events carry only what changed;
* ``!`` events roll a previous event back. ``series-!started-game`` removes a
  whole game (the games left are listed in ``seriesState.games``) and the other
  ``*-!*`` events undo one fact; ``revertedEventId`` points at the original
  event id (used for ``player-!used-ability``).

Traps handled here (docs/DATA_NOTES.md):

* ``seriesState.games`` is cumulative — the live game is ``games[-1]``;
* the round number is ``actor.state.sequenceNumber`` of the **round** actor,
  not the game's ``sequenceNumber`` (that is the game number);
* team sides switch at halftime — sides come from each round's full state;
* a restarted round re-emits ``round-started-freezetime`` with the same round
  number and replaces the earlier record.
"""
from __future__ import annotations

import collections
from typing import Any

from . import common


def _as_int(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _round_no_from_id(round_id: Any) -> int | None:
    """``"round-7"`` -> 7."""
    if isinstance(round_id, str) and round_id.startswith("round-"):
        tail = round_id.split("-", 1)[1]
        return int(tail) if tail.isdigit() else None
    return None


class SeriesReconstructor:
    """Accumulates round state while a series feed is streamed envelope by envelope."""

    def __init__(self, series_id: str):
        self.series_id = series_id
        self.games: dict[str, dict[str, Any]] = {}
        self.event_round: dict[str, tuple[str, int]] = {}
        self.cur_game: str | None = None
        self.cur_round: int | None = None
        self.counts: collections.Counter[str] = collections.Counter()

    # ------------------------------------------------------------------ helpers
    def _game_from_full_state(self, event: dict) -> tuple[str, dict] | None:
        state = event.get("seriesState") or {}
        games = state.get("games") or []
        if not games:
            return None
        game = games[-1]
        gid = game.get("id")
        if not gid:
            return None
        return gid, game

    def _game_hint(self, event: dict) -> str | None:
        found = self._game_from_full_state(event)
        return found[0] if found else self.cur_game

    def _ensure_game(self, gid: str, game_state: dict | None = None) -> dict[str, Any]:
        game = self.games.get(gid)
        if game is None:
            game = {"game_id": gid, "game_number": None, "map": None, "bounds": None, "rounds": {}}
            self.games[gid] = game
        if game_state:
            seq = _as_int(game_state.get("sequenceNumber"))
            if seq is not None:
                game["game_number"] = seq
            m = game_state.get("map") or {}
            if m.get("name"):
                game["map"] = m["name"]
            if m.get("bounds"):
                game["bounds"] = m["bounds"]
        return game

    def _get_round(self, gid: str | None, rn: int | None) -> dict[str, Any] | None:
        if gid is None or rn is None:
            return None
        game = self.games.get(gid)
        return game["rounds"].get(rn) if game else None

    def _drop_game(self, gid: str) -> None:
        self.games.pop(gid, None)
        for eid in [k for k, v in self.event_round.items() if v[0] == gid]:
            self.event_round.pop(eid, None)
        if self.cur_game == gid:
            self.cur_game = None
            self.cur_round = None

    def _new_round(self, game: dict, rn: int, game_state: dict, occurred: str | None) -> dict[str, Any]:
        rec: dict[str, Any] = {
            "series_id": self.series_id,
            "game_id": game["game_id"],
            "game_number": game.get("game_number"),
            "round": rn,
            "map": game.get("map"),
            "bounds": game.get("bounds"),
            "started_at": occurred,
            "started_ts": common.parse_ts(occurred) if occurred else None,
            "action_start": None,
            "action_start_ts": None,
            "teams": {},
            "players": {},
            "winner_team_id": None,
            "win_type": None,
            "winner_side": None,
            "plant": None,
        }
        for team in game_state.get("teams") or []:
            tid = team.get("id")
            rec["teams"][tid] = {
                "name": team.get("name"),
                "side": team.get("side"),
                "money": None,
                "loadout": None,
            }
            for p in team.get("players") or []:
                pos = p.get("position") or {}
                rec["players"][p.get("id")] = {
                    "name": p.get("name"),
                    "team": tid,
                    "character": (p.get("character") or {}).get("name"),
                    "side": team.get("side"),
                    "x": pos.get("x"),
                    "y": pos.get("y"),
                }
        return rec

    # ---------------------------------------------------------------- processing
    def process(self, envelope: dict) -> None:
        occurred = envelope.get("occurredAt")
        for event in envelope.get("events") or []:
            self.counts["events"] += 1
            self._process_event(event, occurred)

    def _process_event(self, e: dict, occurred: str | None) -> None:
        t = e.get("type") or ""
        if "!" in t:
            self.counts["rollback_events"] += 1
            self._rollback(e, t)
            return

        actor = e.get("actor") or {}

        if t == "round-started-freezetime":
            if not e.get("includesFullState"):
                return
            found = self._game_from_full_state(e)
            if not found:
                return
            gid, g = found
            game = self._ensure_game(gid, g)
            rn = _as_int(((actor.get("state") or {}).get("sequenceNumber")))
            if rn is None:
                rn = _round_no_from_id(actor.get("id"))
            if rn is None:
                return
            if rn in game["rounds"]:
                self.counts["rounds_restarted"] += 1
            game["rounds"][rn] = self._new_round(game, rn, g, occurred)
            self.cur_game, self.cur_round = gid, rn
            self.counts["rounds_started"] += 1
            return

        if t == "round-ended-freezetime":
            if not e.get("includesFullState"):
                return
            found = self._game_from_full_state(e)
            if not found:
                return
            gid, g = found
            game = self._ensure_game(gid, g)
            rn = _as_int(((actor.get("state") or {}).get("sequenceNumber")))
            if rn is None:
                rn = self.cur_round
            rnd = game["rounds"].get(rn) if rn is not None else None
            if rnd is None:
                self.counts["freezetime_end_without_start"] += 1
                return
            rnd["action_start"] = occurred
            rnd["action_start_ts"] = common.parse_ts(occurred) if occurred else None
            for team in g.get("teams") or []:
                tid = team.get("id")
                tdat = rnd["teams"].setdefault(tid, {"name": None, "side": None, "money": None, "loadout": None})
                tdat["name"] = tdat.get("name") or team.get("name")
                tdat["side"] = tdat.get("side") or team.get("side")
                tdat["money"] = team.get("money")
                tdat["loadout"] = team.get("loadoutValue")
            self.cur_game, self.cur_round = gid, rn
            return

        if t == "team-won-round":
            rnd = self._get_round(self.cur_game, self.cur_round)
            if rnd is None:
                self.counts["round_win_without_round"] += 1
                return
            winner = actor.get("id")
            delta = actor.get("stateDelta") or {}
            rnd["winner_team_id"] = winner
            rnd["win_type"] = (delta.get("round") or {}).get("winType")
            rnd["winner_side"] = (rnd["teams"].get(winner) or {}).get("side")
            self.counts["rounds_won"] += 1
            return

        if t == "player-completed-plantBomb":
            rnd = self._get_round(self.cur_game, self.cur_round)
            if rnd is None:
                return
            pos = ((actor.get("state") or {}).get("game") or {}).get("position")
            if pos and rnd["plant"] is None:
                rnd["plant"] = {"x": pos.get("x"), "y": pos.get("y"), "player_id": actor.get("id")}
                self.counts["plants"] += 1
            return

        if t == "player-used-ability":
            eid = e.get("id")
            if eid and self.cur_game is not None and self.cur_round is not None:
                self.event_round[eid] = (self.cur_game, self.cur_round)
            return

        if t == "game-started-round":
            # full game state before each round; the round-started-freezetime event carries round context
            found = self._game_from_full_state(e)
            if found:
                self._ensure_game(*found)
                self.cur_game = found[0]
            return

    def _rollback(self, e: dict, t: str) -> None:
        actor = e.get("actor") or {}
        target = e.get("target") or {}
        state = actor.get("state") or {}

        if t == "series-!started-game":
            # authoritative post-rollback game list; games missing from it are gone
            keep = {g.get("id") for g in ((e.get("seriesState") or {}).get("games") or [])}
            for gid in [gid for gid in self.games if gid not in keep]:
                self._drop_game(gid)
            return

        if t == "round-!started-freezetime":
            gid = self._game_hint(e)
            rn = _as_int(state.get("sequenceNumber")) or _round_no_from_id(actor.get("id"))
            game = self.games.get(gid) if gid else None
            if game and rn in game["rounds"]:
                game["rounds"].pop(rn)
            if gid == self.cur_game and rn == self.cur_round:
                self.cur_round = None
            return

        if t == "round-!ended-freezetime":
            gid = self._game_hint(e)
            rn = _as_int(state.get("sequenceNumber")) or _round_no_from_id(actor.get("id"))
            rnd = self._get_round(gid, rn)
            if rnd:
                rnd["action_start"] = None
                rnd["action_start_ts"] = None
                for tdat in rnd["teams"].values():
                    tdat["money"] = None
                    tdat["loadout"] = None
            return

        if t == "team-!won-round":
            rnd = self._get_round(self._game_hint(e), _round_no_from_id(target.get("id")) or self.cur_round)
            if rnd:
                rnd["winner_team_id"] = None
                rnd["win_type"] = None
                rnd["winner_side"] = None
            return

        if t == "player-!completed-plantBomb":
            rnd = self._get_round(self._game_hint(e), self.cur_round)
            if rnd:
                rnd["plant"] = None
            return

        if t == "player-!used-ability":
            reverted = e.get("revertedEventId")
            if reverted:
                self.event_round.pop(reverted, None)
            return
        # other rollbacks (kills, damage, items, clocks, timeouts) do not touch round context

    # -------------------------------------------------------------------- output
    def result(self) -> dict[str, Any]:
        rounds: list[dict[str, Any]] = []
        void_rounds: list[dict[str, Any]] = []
        games: list[dict[str, Any]] = []
        for gid, game in self.games.items():
            rlist: list[dict[str, Any]] = []
            for rn in sorted(game["rounds"]):
                rnd = game["rounds"][rn]
                # a round that started but never produced a winner is a void/aborted
                # round (two such rounds exist in the pool: a technical restart where
                # the round number moved on without a team-won-round event). It is not
                # a played round, so it is reported separately and kept out of stats.
                if rnd.get("winner_team_id"):
                    rlist.append(rnd)
                else:
                    void_rounds.append(rnd)
            rounds.extend(rlist)
            games.append({
                "game_id": gid,
                "game_number": game.get("game_number"),
                "map": game.get("map"),
                "bounds": game.get("bounds"),
                "rounds": [r["round"] for r in rlist],
            })
        games.sort(key=lambda g: (g.get("game_number") or 0))
        rounds.sort(key=lambda r: (r.get("game_number") or 0, r["round"]))
        counts = dict(self.counts)
        counts["void_rounds"] = len(void_rounds)
        return {
            "series_id": self.series_id,
            "games": games,
            "rounds": rounds,
            "void_rounds": void_rounds,
            "event_round": self.event_round,
            "counts": counts,
        }


def reconstruct_series(series_id: str) -> dict[str, Any]:
    """Stream a feed once and return ``{'games', 'rounds', 'event_round', 'counts'}``."""
    rec = SeriesReconstructor(series_id)
    for envelope in common.iter_envelopes(series_id):
        rec.process(envelope)
    return rec.result()
