"""Tests for the Day-1 pipeline (ingest / rounds / casts / verify).

Unit tests use small synthetic events and never need GRID data. Integration
tests run only when the GRID starter clone has the series checked out
(``STL_DATA_DIR``); they are skipped otherwise.
"""
from __future__ import annotations

import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pipeline import casts, common, ingest, rounds, verify  # noqa: E402

DATA = common.data_dir()


# --------------------------------------------------------------------- helpers
def _team(tid, name, side, *, score=0, money=4000, loadout=0, players=None):
    return {
        "id": tid, "name": name, "side": side, "score": score,
        "money": money, "loadoutValue": loadout,
        "players": players or [],
    }


def _player(pid, name, character, x, y, team_id=None):
    p = {"id": pid, "name": name, "character": {"name": character}, "position": {"x": x, "y": y}}
    if team_id:
        p["teamId"] = team_id
    return p


def _game_state(gid, number, map_name, teams):
    return {
        "id": gid, "sequenceNumber": number,
        "map": {"name": map_name, "bounds": {"min": {"x": -100.0, "y": -100.0}, "max": {"x": 100.0, "y": 100.0}}},
        "teams": teams,
    }


def _env(*events, occurred="2026-01-01T00:00:00.000Z"):
    return {"occurredAt": occurred, "events": list(events)}


def _win(team_id, *, occurred="2026-01-01T00:01:00.000Z", win_type="opponentEliminated"):
    return _env({"id": f"w-{team_id}", "type": "team-won-round",
                 "actor": {"id": team_id, "stateDelta": {"round": {"winType": win_type}}}}, occurred=occurred)


def _round_start(gid, map_name, number, round_no, *, occurred, sides=("defender", "attacker"), prior_games=1):
    teams = [
        _team("10", "Alpha", sides[0], players=[_player("p1", "A1", "cypher", 1.0, 2.0)]),
        _team("20", "Beta", sides[1], players=[_player("p2", "B1", "omen", 3.0, 4.0)]),
    ]
    game = _game_state(gid, number, map_name, teams)
    games = [game] if prior_games == 1 else [
        _game_state("old-game", 1, "ascent", teams), game,
    ]
    return {
        "id": f"rs-{gid}-{round_no}", "type": "round-started-freezetime", "includesFullState": True,
        "actor": {"type": "round", "id": f"round-{round_no}",
                  "state": {"sequenceNumber": round_no}},
        "seriesState": {"games": games},
    }


# ------------------------------------------------------------- rounds: unit tests
def test_active_game_is_last_game_and_round_no_from_round_actor():
    rec = rounds.SeriesReconstructor("s1")
    # two games in the full state: round context must come from games[-1] (not games[0])
    ev = _round_start("game-2", "ascent", 2, round_no=7, occurred="2026-01-01T00:10:00.000Z", prior_games=2)
    rec.process(_env(ev, occurred="2026-01-01T00:10:00.000Z"))
    rec.process(_win("10"))
    res = rec.result()
    assert [g["game_id"] for g in res["games"]] == ["game-2"]
    r = res["rounds"][0]
    assert r["game_id"] == "game-2" and r["game_number"] == 2
    assert r["round"] == 7
    assert r["map"] == "ascent"
    assert r["teams"]["10"]["side"] == "defender"
    assert r["players"]["p1"]["character"] == "cypher"


def test_freeze_time_end_sets_action_start_and_buy_economy():
    rec = rounds.SeriesReconstructor("s1")
    rec.process(_env(_round_start("g1", "haven", 1, 1, occurred="2026-01-01T00:00:00.000Z")))
    ended = {
        "id": "rs-end", "type": "round-ended-freezetime", "includesFullState": True,
        "actor": {"type": "round", "id": "round-1", "state": {"sequenceNumber": 1}},
        "seriesState": {"games": [{
            "id": "g1", "sequenceNumber": 1, "map": {"name": "haven"},
            "teams": [
                _team("10", "Alpha", "defender", money=150, loadout=3850),
                _team("20", "Beta", "attacker", money=50, loadout=4400),
            ],
        }]},
    }
    rec.process(_env(ended, occurred="2026-01-01T00:00:30.000Z"))
    won = {"id": "w1", "type": "team-won-round", "actor": {"id": "20", "stateDelta": {"round": {"winType": "bombDetonated"}}}}
    rec.process(_env(won, occurred="2026-01-01T00:02:00.000Z"))
    r = rec.result()["rounds"][0]
    assert r["action_start"] == "2026-01-01T00:00:30.000Z"
    assert r["action_start_ts"] == common.parse_ts("2026-01-01T00:00:30.000Z")
    assert r["teams"]["10"]["loadout"] == 3850 and r["teams"]["10"]["money"] == 150
    assert r["winner_team_id"] == "20" and r["win_type"] == "bombDetonated"
    assert r["winner_side"] == "attacker"


def test_halftime_side_switch_comes_from_round_full_state():
    rec = rounds.SeriesReconstructor("s1")
    rec.process(_env(_round_start("g1", "lotus", 1, 12, occurred="2026-01-01T00:00:00.000Z", sides=("defender", "attacker"))))
    rec.process(_win("10"))
    rec.process(_env(_round_start("g1", "lotus", 1, 13, occurred="2026-01-01T01:00:00.000Z", sides=("attacker", "defender"))))
    rec.process(_win("10"))
    res = rec.result()
    assert res["rounds"][0]["teams"]["10"]["side"] == "defender"
    assert res["rounds"][1]["teams"]["10"]["side"] == "attacker"
    assert res["rounds"][1]["players"]["p1"]["side"] == "attacker"


def test_restarted_round_replaces_previous_record():
    rec = rounds.SeriesReconstructor("s1")
    rec.process(_env(_round_start("g1", "split", 1, 1, occurred="2026-01-01T00:00:00.000Z", sides=("defender", "attacker")), occurred="2026-01-01T00:00:00.000Z"))
    rec.process(_env(_round_start("g1", "split", 1, 1, occurred="2026-01-01T00:01:00.000Z", sides=("attacker", "defender")), occurred="2026-01-01T00:01:00.000Z"))
    rec.process(_win("10"))
    res = rec.result()
    assert len(res["rounds"]) == 1
    assert res["rounds"][0]["started_at"] == "2026-01-01T00:01:00.000Z"
    assert res["rounds"][0]["teams"]["10"]["side"] == "attacker"


def test_rollback_round_start_removes_round_and_reverts_ability_join():
    rec = rounds.SeriesReconstructor("s1")
    rec.process(_env(_round_start("g1", "bind", 1, 1, occurred="2026-01-01T00:00:00.000Z")))
    ability = {"id": "ab-1", "type": "player-used-ability", "actor": {"id": "p1"}}
    rec.process(_env(ability, occurred="2026-01-01T00:00:05.000Z"))
    assert "ab-1" in rec.event_round
    undo = {"id": "u1", "type": "player-!used-ability", "actor": {"id": "p1"},
            "revertedEventId": "ab-1", "target": {"type": "ability", "id": "trapwire"}}
    rec.process(_env(undo, occurred="2026-01-01T00:00:06.000Z"))
    assert "ab-1" not in rec.event_round

    undo_round = {"id": "u2", "type": "round-!started-freezetime",
                  "actor": {"type": "round", "id": "round-1", "state": {"sequenceNumber": 1}},
                  "seriesState": {"games": [{"id": "g1", "sequenceNumber": 1, "map": {"name": "bind"}, "teams": []}]}}
    rec.process(_env(undo_round, occurred="2026-01-01T00:00:07.000Z"))
    assert rec.result()["rounds"] == []


def test_series_rollback_drops_game_not_in_full_state():
    rec = rounds.SeriesReconstructor("s1")
    rec.process(_env(_round_start("g1", "haven", 1, 1, occurred="2026-01-01T00:00:00.000Z")))
    rec.process(_env({"id": "w", "type": "team-won-round", "actor": {"id": "10", "stateDelta": {}}}))
    rec.process(_env(_round_start("g2", "haven", 2, 1, occurred="2026-01-01T00:30:00.000Z", prior_games=1)))
    assert len(rec.games) == 2
    # roll back the second game entirely: the post-rollback full state lists only g1
    rollback = {"id": "rb", "type": "series-!started-game", "includesFullState": True,
                "actor": {"type": "series", "id": "s1"},
                "seriesState": {"games": [{"id": "g1", "sequenceNumber": 1, "map": {"name": "haven"}, "teams": []}]}}
    rec.process(_env(rollback, occurred="2026-01-01T00:40:00.000Z"))
    res = rec.result()
    assert [g["game_id"] for g in res["games"]] == ["g1"]


def test_round_without_winner_is_reported_as_void_not_counted():
    rec = rounds.SeriesReconstructor("s1")
    rec.process(_env(_round_start("g1", "pearl", 1, 1, occurred="2026-01-01T00:00:00.000Z")))
    rec.process(_env(_round_start("g1", "pearl", 1, 2, occurred="2026-01-01T00:02:00.000Z")))
    rec.process(_env({"id": "w", "type": "team-won-round", "actor": {"id": "10", "stateDelta": {}}}))
    res = rec.result()
    assert [r["round"] for r in res["rounds"]] == [2]
    assert [r["round"] for r in res["void_rounds"]] == [1]
    assert res["counts"]["void_rounds"] == 1


# -------------------------------------------------------------- casts: unit tests
def _cast_row(quality, *, interp=True, before=True, after=True, x=10.0):
    rec = {"quality": quality}
    if interp:
        rec["interpolated"] = {"position": {"x": x, "y": 20.0, "z": 0.0}, "view": {"x": 1.0, "y": 0.0, "z": 0.0}}
    if before:
        rec["frame_before"] = {"offset_ms": -30, "position": {"x": 1.0, "y": 2.0, "z": 0.0}, "view": {"x": 0.0, "y": 1.0, "z": 0.0}}
    if after:
        rec["frame_after"] = {"offset_ms": 170, "position": {"x": 3.0, "y": 4.0, "z": 0.0}, "view": {"x": 0.0, "y": 1.0, "z": 0.0}}
    return rec


def test_resolve_cast_state_ok_uses_interpolated():
    state, source = casts.resolve_cast_state(_cast_row("ok", x=42.0))
    assert source == "interpolated" and state[0] == 42.0 and state[1] == 20.0


def test_resolve_cast_state_gap_exceeded_uses_nearest_frame():
    rec = _cast_row("gap_exceeded")
    rec["frame_after"] = {"offset_ms": 900, "position": {"x": 9.0, "y": 9.0, "z": 0.0}, "view": {"x": 0.0, "y": 0.0, "z": 1.0}}
    state, source = casts.resolve_cast_state(rec)
    assert source == "frame" and state[0] == 1.0 and state[1] == 2.0  # frame_before is closer (-30 vs 900)


def test_resolve_cast_state_missing_rules():
    assert casts.resolve_cast_state(_cast_row("missing_both", interp=False, before=False, after=False)) is None
    state, source = casts.resolve_cast_state(_cast_row("missing_after", before=True, after=False))
    assert source == "interpolated" and state[0] == 10.0


def test_classify_precision():
    assert casts.classify_precision(200.0) == "high-5hz"
    assert casts.classify_precision(1000.0) == "low-1hz"
    assert casts.classify_precision(None) == "unknown"


# ------------------------------------------------------------- verify: unit tests
def _meta_game(gid, number, map_name, winner, s1, s2):
    return {"game_id": gid, "game_number": number, "map": map_name, "winner_team_id": winner,
            "team1_id": "10", "team1_name": "Alpha", "team1_score": s1,
            "team2_id": "20", "team2_name": "Beta", "team2_score": s2}


def _result_from_scores(sid, gid, number, map_name, winners):
    rounds = []
    for i, w in enumerate(winners, start=1):
        rounds.append({"series_id": sid, "game_id": gid, "game_number": number, "round": i,
                       "map": map_name, "action_start_ts": 1.0, "winner_team_id": w})
    return {"series_id": sid, "games": [{"game_id": gid, "game_number": number, "map": map_name}],
            "rounds": rounds}


def test_verify_series_accepts_consistent_result():
    res = _result_from_scores("s1", "g1", 1, "haven", ["20"] * 5 + ["10"] * 13)
    report = verify.verify_series([_meta_game("g1", 1, "haven", "10", 13, 5)], res)
    assert report["issues"] == []


def test_verify_series_flags_count_map_and_winner_mismatch():
    res = _result_from_scores("s1", "g1", 1, "lotus", ["10"] * 12 + ["20"] * 5)
    res["rounds"][-1]["winner_team_id"] = "20"
    report = verify.verify_series([_meta_game("g1", 1, "haven", "10", 13, 5)], res)
    kinds = report["counts"]
    assert kinds.get("round_count_mismatch") == 1
    assert kinds.get("map_mismatch") == 1
    assert kinds.get("winner_mismatch") == 1


# --------------------------------------------------------------- ingest: unit test
def test_summarise_pool_counts_and_excludes_invalid():
    pool = {"events": ["E"], "series": [
        {"series_id": "s1", "event": "E", "valid": True, "games": [
            {"map": "haven", "patch": "10.0", "team1_id": "10", "team1_name": "Alpha", "team1_score": 13,
             "team2_id": "20", "team2_name": "Beta", "team2_score": 5, "started_at": "2026-01-01T00:00:00Z"},
        ]},
        {"series_id": "s2", "event": "E", "valid": False, "games": [
            {"map": "bind", "patch": "10.0", "team1_id": "10", "team1_name": "Alpha", "team1_score": 13,
             "team2_id": "20", "team2_name": "Beta", "team2_score": 0, "started_at": "2026-01-02T00:00:00Z"},
        ]},
    ]}
    s = ingest.summarise_pool(pool)
    assert s["series_pool"] == 2 and s["series_valid"] == 1 and s["series_excluded_invalid"] == 1
    assert s["games_valid"] == 1 and s["rounds_expected"] == 18
    assert s["maps"] == {"haven": {"games": 1, "rounds_expected": 18}}
    assert s["teams"]["Alpha"]["games"] == 1


# ----------------------------------------------------------- integration th data
HAS_PROBE = (DATA / "val" / "events_2972936_grid.jsonl.zst").exists() and (
    DATA / "val-ability-supplements" / "2972936.jsonl.zst").exists()
HAS_POOL = HAS_PROBE and (DATA / "val" / "events_2819690_grid.jsonl.zst").exists()


@pytest.mark.skipif(not HAS_PROBE, reason="GRID data not checked out")
def test_integration_gc_2026_series_matches_meta():
    import json
    idx_path = common.derive_dir() / "index.json"
    if idx_path.exists():
        index = json.loads(idx_path.read_text(encoding="utf-8"))
        meta = ingest.meta_games_for(index)
    else:
        meta = {s["series_id"]: s["games"] for s in ingest.build_pool()["series"]}
    res = rounds.reconstruct_series("2972936")
    ext = casts.extract_setup_casts("2972936", res)
    report = verify.verify_series(meta["2972936"], res)
    assert report["issues"] == []
    assert len(res["rounds"]) == 62
    assert len(ext["casts"]) == 137
    assert ext["precision"] == "high-5hz"
    for c in ext["casts"]:
        assert 0.0 <= c["t"] <= common.SETUP_WINDOW_S
        assert c["kind"] in ("placed", "thrown")
        assert c["ability"] in common.SETUP_UTIL


@pytest.mark.skipif(not HAS_POOL, reason="GRID data not checked out")
def test_integration_vct_2025_series_is_low_precision_and_matches_meta():
    import json
    idx_path = common.derive_dir() / "index.json"
    if idx_path.exists():
        index = json.loads(idx_path.read_text(encoding="utf-8"))
        meta = ingest.meta_games_for(index)
    else:
        meta = {s["series_id"]: s["games"] for s in ingest.build_pool()["series"]}
    res = rounds.reconstruct_series("2819690")
    ext = casts.extract_setup_casts("2819690", res)
    report = verify.verify_series(meta["2819690"], res)
    assert report["issues"] == []
    assert len(res["rounds"]) == 40
    assert len(ext["casts"]) == 104
    assert ext["precision"] == "low-1hz"
    assert ext["median_frame_gap_ms"] and ext["median_frame_gap_ms"] > 600
