"""Tests for the Day-5 Counter-Strat Compiler, Scout Card packs and pack guard."""
from __future__ import annotations

import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pipeline import (build_pack, common, confidence, counter, dataset, emit,  # noqa: E402
                      playbook)

MAP = "testmap"
UV = {"x_multiplier": 1e-4, "y_multiplier": -1e-4,
      "x_scalar_to_add": 0.5, "y_scalar_to_add": 0.5}
CAL = {"maps": {MAP: {
    "map": MAP, "display_name": "Test Map", "uv": UV,
    "anchors": {
        "sites": {"A": {"uv": [0.2, 0.2]}, "B": {"uv": [0.8, 0.8]}},
        "spawns": {"attacker": {"uv": [0.5, 0.95]}, "defender": {"uv": [0.5, 0.05]}},
    },
}}}

# UV helpers: u -> y, v -> x (axes swapped in the calibration)
UV_A = (0.2, 0.2)          # x=3000, y=-3000
UV_B = (0.8, 0.8)          # x=-3000, y=3000
UV_MID = (0.5, 0.55)       # x=-500, y=500


def _xy(u, v):
    return dataset.xy_from_uv(u, v, UV)


def _round(series="s1", game="g1", number=1, rnd=1, *, plant_uv=None,
           winner_side="attacker", started_ts=1000.0, team="10", team_name="Alpha",
           opponent="Beta"):
    rec = {
        "series_id": series, "game_id": game, "game_number": number, "round": rnd,
        "map": MAP, "started_at": "2027-01-01T00:00:00.000Z", "started_ts": started_ts,
        "teams": {team: {"name": team_name, "side": "defender"},
                  "99": {"name": opponent, "side": "attacker"}},
        "players": {}, "winner_side": winner_side, "winner_team_id": team if winner_side == "defender" else "99",
        "plant": None,
    }
    if plant_uv is not None:
        x, y = _xy(*plant_uv)
        rec["plant"] = {"x": x, "y": y, "player_id": "p9"}
    return rec


def _cast(rec, ability="trapwire", character="cypher", u=0.2, v=0.2, t=1.0,
          kind="placed", team="10", player="p1", precision="high-5hz", quality="ok"):
    x, y = _xy(u, v)
    return {
        "series_id": rec["series_id"], "game_id": rec["game_id"], "round": rec["round"],
        "map": MAP, "player_id": player, "name": player, "character": character,
        "team_id": team, "team_name": "Alpha", "ability": ability, "kind": kind,
        "slot": "ABILITY_1", "quality": quality, "position_source": "interpolated",
        "precision": precision, "t": t, "x": x, "y": y, "z": 0.0,
        "vx": 0.0, "vy": 0.0, "vz": 0.0,
    }


def _attack_cast(rec, ability="recon-bolt", character="sova", u=0.45, v=0.6,
                 t=2.0, player="p9"):
    x, y = _xy(u, v)
    return {
        "series_id": rec["series_id"], "game_id": rec["game_id"], "round": rec["round"],
        "map": MAP, "player_id": player, "name": player, "character": character,
        "team_id": "99", "team_name": "Beta", "ability": ability, "slot": "ABILITY_1",
        "quality": "ok", "position_source": "interpolated", "precision": "high-5hz",
        "t": t, "x": x, "y": y, "z": 0.0,
    }


def _casts_by_round(rows):
    out = {}
    for c in rows:
        out.setdefault(dataset.round_key(c), []).append(c)
    return out


# ------------------------------------------------------------- site exposure
def test_site_exposure_scores_and_recommendation():
    rounds = []
    casts = []
    # Site A: 4 planted rounds, attackers win 3, all 4 rounds have utility on A -> cover 1.0
    for i in range(4):
        r = _round(rnd=i + 1, plant_uv=UV_A, winner_side="attacker" if i < 3 else "defender")
        rounds.append(r)
        casts.append(_cast(r, u=UV_A[0], v=UV_A[1], t=1.0 + i * 0.1))
    # Site B: 4 planted rounds, attackers win 1, no utility near B (casts on A) -> cover 0.0
    for i in range(4):
        r = _round(rnd=i + 5, plant_uv=UV_B, winner_side="attacker" if i == 0 else "defender")
        rounds.append(r)
        casts.append(_cast(r, u=UV_A[0], v=UV_A[1], t=1.0 + i * 0.1))
    exp = counter.build_site_exposure("10", "Alpha", MAP, rounds, _casts_by_round(casts),
                                      CAL, {})
    assert exp["recommended_site"] == "B"
    by_site = {s["site"]: s for s in exp["sites"]}
    a, b = by_site["A"], by_site["B"]
    assert a["attack_rounds"] == 4 and a["attacker_wins"] == 3
    assert a["attacker_win_rate"] == pytest.approx(0.75)
    assert a["utility_cover_share"] == 1.0
    assert a["exposure_score"] == pytest.approx(100 * 0.45 * 0.75, abs=0.1)
    assert a["tier"] == "stacked"
    assert b["attacker_win_rate"] == pytest.approx(0.25)
    assert b["utility_cover_share"] == 0.0
    assert b["exposure_score"] == pytest.approx(100 * (0.55 + 0.45 * 0.25), abs=0.1)
    assert b["tier"] == "thin"
    assert a["wilson95"][0] <= a["attacker_win_rate"] <= a["wilson95"][1]
    assert a["confidence"]["verdict"] in ("noise", "mixed", "likely_habit", "real_habit")
    assert "exposure" in exp["recommended_reason"]


def test_site_exposure_without_calibration_returns_empty():
    exp = counter.build_site_exposure("10", "Alpha", "no-such-map", [], {}, CAL, {})
    assert exp == {"sites": [], "recommended_site": None, "recommended_reason": None}


# --------------------------------------------------------------------- gap map
def test_gap_map_rasters_and_lanes():
    rounds, casts = [], []
    for i in range(6):
        r = _round(rnd=i + 1, plant_uv=UV_B, winner_side="attacker")
        rounds.append(r)
        # coverage is stacked on A only; B approach stays uncovered
        casts.append(_cast(r, u=UV_A[0], v=UV_A[1], t=1.0))
    gap = counter.build_gap_map("10", MAP, rounds, _casts_by_round(casts), CAL, grid_n=16)
    n = gap["grid_n"]
    assert n == 16
    for key in ("coverage", "traffic", "gap"):
        assert len(gap[key]) == n * n
        assert all(0 <= v <= 100 for v in gap[key])
    assert max(gap["coverage"]) == 100
    assert max(gap["gap"]) == 100
    assert gap["gap_lanes"], "expected at least one uncovered approach lane"
    lanes = gap["gap_lanes"]
    assert [l["rank"] for l in lanes] == list(range(1, len(lanes) + 1))
    assert lanes[0]["gap"] >= lanes[-1]["gap"]
    first = lanes[0]
    assert 0 <= first["u"] <= 1 and 0 <= first["v"] <= 1
    assert first["site"] in ("A", "B")
    assert first["rounds_through"] >= 1
    assert "approach" in first["label"]


def test_gap_map_without_calibration_is_zeros():
    gap = counter.build_gap_map("10", "unknown", [], {}, CAL, grid_n=8)
    assert gap["gap_lanes"] == []
    assert gap["coverage"] == [0] * 64 and gap["gap"] == [0] * 64


# ----------------------------------------------------------------- clear spots
def _synthetic_group():
    """Two near-identical rounds (Setup A, n=2) + one different round."""
    rounds, casts = [], []
    for i in range(2):
        r = _round(rnd=i + 1, plant_uv=UV_A, winner_side="attacker", team="10")
        rounds.append(r)
        casts.append(_cast(r, ability="trapwire", character="cypher", u=UV_A[0], v=UV_A[1], t=0.5))
        casts.append(_cast(r, ability="dark-cover", character="omen", u=UV_MID[0], v=UV_MID[1], t=0.6))
    r3 = _round(rnd=3, plant_uv=UV_B, winner_side="defender", team="10")
    rounds.append(r3)
    casts.append(_cast(r3, ability="alarmbot", character="killjoy", u=UV_B[0], v=UV_B[1], t=0.5))
    game_meta = {r["game_id"]: {"event": "Test Event", "patch": "10.00"} for r in rounds}
    by_round = _casts_by_round(casts)
    group = playbook.build_group("10", "Alpha", MAP, rounds, by_round, CAL, game_meta)
    return rounds, casts, group


def test_clear_spots_uses_attacker_casts():
    rounds, _, group = _synthetic_group()
    assert group["clusters"][0]["name"] == "Setup A" and group["clusters"][0]["n"] == 2
    member = group["clusters"][0]
    attack = []
    for i, ref in enumerate(member["rounds"]):
        rec = {"series_id": ref["series_id"], "game_id": ref["game_id"], "round": ref["round"]}
        attack.append(_attack_cast(rec, ability="recon-bolt", u=0.45, v=0.60, t=1.0 + i))
        attack.append(_attack_cast(rec, ability="recon-bolt", u=0.46, v=0.61, t=2.0 + i))
        # a far-away cast of the same ability happens in one round only -> single-round bucket, dropped
        if i == 0:
            attack.append(_attack_cast(rec, ability="recon-bolt", u=0.05, v=0.95, t=3.0 + i))
    attack_by_round = _casts_by_round(attack)
    round_lookup = {dataset.round_key(r): r for r in rounds}
    spots = counter.build_clear_spots(group, round_lookup, attack_by_round, CAL, MAP)
    assert spots, "expected a recurring clear spot"
    spot = spots[0]
    assert spot["kind"] == "cast"
    assert spot["ability"] == "recon-bolt"
    assert spot["character"] == "sova"
    assert spot["purpose"] == "info"
    assert spot["against_setup"] == "Setup A"
    assert spot["n_rounds"] == 2
    assert spot["n_casts"] == 4
    assert spot["attacker_win_rate"] == 1.0
    assert 0 <= spot["u"] <= 1 and 0 <= spot["v"] <= 1
    assert len(spot["evidence_rounds"]) == 2
    assert all(set(r) == {"series_id", "game_id", "round"} for r in spot["evidence_rounds"])
    # single-round bucket far away was dropped
    assert all(s["n_rounds"] >= 2 for s in spots)


def test_clear_spots_fallback_to_plant_spots():
    rounds, _, group = _synthetic_group()
    round_lookup = {dataset.round_key(r): r for r in rounds}
    spots = counter.build_clear_spots(group, round_lookup, {}, CAL, MAP)
    assert spots and all(s["kind"] == "plant_spot" for s in spots)
    assert spots[0]["n_rounds"] == 2 and spots[0]["attacker_win_rate"] == 1.0


# ------------------------------------------------------------------ scout card
def test_scout_card_structure_and_mirror_flag():
    rounds, casts, group = _synthetic_group()
    game_meta = {r["game_id"]: {"event": "Test Event", "patch": "10.00"} for r in rounds}
    by_round = _casts_by_round(casts)
    round_lookup = {dataset.round_key(r): r for r in rounds}
    attack = []
    for ref in group["clusters"][0]["rounds"]:
        rec = {"series_id": ref["series_id"], "game_id": ref["game_id"], "round": ref["round"]}
        attack.append(_attack_cast(rec, ability="recon-bolt", u=0.45, v=0.60))
    attack_by_round = _casts_by_round(attack)
    entry = counter.build_counter_for_group(group, rounds, by_round, attack_by_round,
                                            round_lookup, CAL, game_meta, generated_at="T")
    card = entry["scout_card"]
    assert card["card_version"] == 1
    assert card["team"] == {"id": "10", "name": "Alpha"}
    assert card["map"] == MAP and card["map_display"] == "Test Map"
    assert card["self_scout"] is False and card["mirror"] == "opponent"
    assert card["scope"]["defense_rounds"] == 3
    assert card["scope"]["rounds_with_setup"] == 3
    assert card["scope"]["patches"] == ["10.00"]
    assert card["top_setups"] and card["top_setups"][0]["name"] == "Setup A"
    assert card["top_setups"][0]["confidence"]["verdict"]
    assert card["recommended_site"] in ("A", "B")
    assert card["gap_map"]["grid_n"] == counter.GRID_N
    assert len(card["gap_map"]["gap"]) == counter.GRID_N ** 2
    assert card["clear_spots"]
    kinds = {c["kind"] for c in card["claims"]}
    assert "setup_frequency" in kinds
    assert card["confidence_method"]["precision_weights"] == confidence.PRECISION_WEIGHT
    assert emit.find_violations(card) == []

    # mirror flag: same compiler on Cloud9 team id 79
    mirror_group = dict(group, team_id="79", team_name="Cloud9")
    mirror_entry = counter.build_counter_for_group(mirror_group, rounds, by_round,
                                                   attack_by_round, round_lookup, CAL,
                                                   game_meta, generated_at="T")
    mirror_card = mirror_entry["scout_card"]
    assert mirror_card["self_scout"] is True
    assert mirror_card["mirror"] == "self_scout"
    assert mirror_card["headline"].startswith("Self-Scout Mirror — ")


# ----------------------------------------------------------------- pack guard
def test_emit_guard_rejects_raw_rows_and_accepts_aggregates():
    raw_cast = {"ability": "trapwire", "t": 1.2, "x": 10.0, "y": 20.0}
    assert emit.find_violations(raw_cast)
    assert emit.find_violations({"rounds": [{"series_id": "s", "round": 1, "x": 5.0}]})
    assert emit.find_violations({"nested": [{"grid_event_id": "abc"}]})
    assert emit.find_violations({"list": list(range(emit.MAX_LIST_LEN + 1))})
    good = {"n": 3, "items": [{"ability": "trapwire", "share": 0.5, "u": 0.2, "v": 0.3}],
            "rounds": [{"series_id": "s", "game_id": "g", "round": 1}],
            "raster": [0] * 16}
    assert emit.find_violations(good) == []
    emit.validate_aggregate(good)
    with pytest.raises(ValueError):
        emit.validate_aggregate({"bad": raw_cast})


def test_slugify_and_unique_slugs():
    assert build_pack.slugify("Cloud9 GC") == "cloud9-gc"
    assert build_pack.slugify("KRÜ Esports") == "kru-esports"
    assert build_pack.slugify("MIBR (1)") == "mibr-1"
    assert build_pack.slugify(":3") == "3"
    teams = {"1": {"name": "Cloud9"}, "2": {"name": "Cloud9 GC"}, "3": {"name": "Cloud9"}}
    slugs = build_pack._unique_slugs(teams)
    assert len(set(slugs.values())) == 3


# ---------------------------------------------------------------- integration
@pytest.mark.skipif(not (common.derive_dir() / "rounds.jsonl.gz").exists(),
                    reason="derived rounds unavailable")
def test_real_cloud9_scout_cards():
    derive = common.derive_dir()
    pb = playbook.build_playbook(team_ids=["79", "3429"], maps=["lotus"])
    ctr = counter.build_counter(playbook=pb, derive_dir=derive)
    card79 = counter.get_card(ctr, "79", "lotus")
    cardgc = counter.get_card(ctr, "3429", "lotus")
    assert card79 and cardgc
    assert card79["self_scout"] is True and cardgc["self_scout"] is True
    for card in (card79, cardgc):
        assert card["scope"]["defense_rounds"] > 0
        assert card["top_setups"] and card["top_setups"][0]["n"] >= 2
        assert {s["site"] for s in card["site_exposure"]} >= {"A", "B"}
        assert len(card["gap_map"]["gap"]) == card["gap_map"]["grid_n"] ** 2
        assert 1 <= len(card["gap_map"]["gap_lanes"]) <= counter.LANE_MAX
        assert card["clear_spots"] and all(s["n_rounds"] >= 2 for s in card["clear_spots"])
        assert emit.find_violations(card) == []
    # Cloud9 GC's Lotus Setup A was a recurring real habit in the Day-3 run
    assert cardgc["top_setups"][0]["confidence"]["verdict"] in ("real_habit", "likely_habit", "mixed")


@pytest.mark.skipif(not (common.derive_dir() / "rounds.jsonl.gz").exists(),
                    reason="derived rounds unavailable")
def test_build_pack_writes_valid_index_and_mirror(tmp_path):
    derive = common.derive_dir()
    pb = playbook.build_playbook(team_ids=["79"], maps=["lotus"])
    ctr = counter.build_counter(playbook=pb, derive_dir=derive)
    result = build_pack.build(out_dir=tmp_path, derive_dir=derive, playbook=pb, counter=ctr)
    assert result["teams"] == 1 and result["cards"] == 1
    assert result["self_scout_cards"] == 1
    index = json.loads((tmp_path / "index.json").read_text(encoding="utf-8"))
    assert index["teams"][0]["slug"] == "cloud9"
    href = index["teams"][0]["maps"]["lotus"]["href"]
    assert href == "scout_cards/cloud9/lotus.json"
    card = json.loads((tmp_path / href).read_text(encoding="utf-8"))
    assert emit.find_violations(card) == []
    mirror = json.loads((tmp_path / "selfscout.json").read_text(encoding="utf-8"))
    assert mirror["teams"][0]["name"] == "Cloud9"
    assert "lotus" in index["maps"] and index["maps"]["lotus"]["uv"]
