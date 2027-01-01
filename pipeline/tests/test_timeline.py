"""Tests for Ghost Round timelines."""
import gzip
import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pipeline import common, timeline  # noqa: E402


@pytest.fixture
def example():
    record = {"series_id": "s", "game_id": "game-one", "game_number": 1, "round": 2,
              "map": "test", "started_at": "start", "action_start": "action",
              "teams": {"a": {"name": "Alpha", "side": "defender", "loadout": 42, "money": 1}},
              "players": {"z": {"name": "Zed", "team": "a", "character": "cypher", "side": "defender", "x": 2, "y": 3},
                          "a": {"name": "Amy", "team": "a", "character": "sage", "side": "attacker", "x": 1, "y": 2}},
              "plant": {"x": 2, "y": 3, "player_id": "a"}}
    calibration = {"maps": {"test": {"uv": {"x_multiplier": 0.1, "y_multiplier": 0.2,
                                             "x_scalar_to_add": 0.01, "y_scalar_to_add": 0.02},
                                      "anchors": {"sites": {"A": {"uv": [0.31, 0.42]},
                                                            "B": {"uv": [0.9, 0.9]}}}}}}
    def cast(t, pid, kind="placed"):
        return {"series_id": "s", "game_id": "game-one", "round": 2, "t": t, "player_id": pid,
                "name": "Zed", "team_name": "Alpha", "character": "cypher", "ability": "trapwire",
                "kind": kind, "slot": 1, "x": 2, "y": 3, "vx": 1, "vy": 2, "vz": 3,
                "quality": "ok", "position_source": "frame", "precision": "low-1hz"}
    return record, [cast(25, "z", "thrown"), cast(-0.1, "z"), cast(0, "z"),
                    cast(0, "a"), cast(25.1, "z")], calibration


def test_build_timeline(example):
    record, casts, calibration = example
    result = timeline.build_timeline(record, casts, calibration)
    assert [p["player_id"] for p in result["standing"]] == ["a", "z"]
    assert [(c["t"], c["player_id"]) for c in result["casts"]] == [(0, "a"), (0, "z"), (25, "z")]
    assert (result["standing"][1]["u"], result["standing"][1]["v"]) == (0.31, 0.42)
    assert (result["casts"][0]["u"], result["casts"][0]["v"]) == (0.31, 0.42)
    assert result["casts"][0]["aim"] == {"x": 1, "y": 2, "z": 3}
    assert result["plant"] == {"x": 2, "y": 3, "u": 0.31, "v": 0.42, "site": "A"}
    assert result["counts"] == {"standing": 2, "setup_casts": 3, "placed": 2, "thrown": 1}
    assert result["teams"]["a"] == {"name": "Alpha", "side": "defender", "loadout": 42}
    calibration["maps"]["test"]["anchors"]["sites"] = {}
    assert timeline.build_timeline(record, [], calibration)["plant"]["site"] is None
    record["plant"] = None
    assert timeline.build_timeline(record, [], calibration)["plant"] is None


def test_loading_and_selection(example, tmp_path):
    record, casts, calibration = example
    for name, rows in (("rounds.jsonl.gz", [record]), ("setup_casts.jsonl.gz", casts)):
        with gzip.open(tmp_path / name, "wt", encoding="utf-8") as stream:
            for row in rows:
                stream.write(json.dumps(row) + "\n")
    (tmp_path / "calibration.json").write_text(json.dumps(calibration), encoding="utf-8")
    assert timeline.load_derive(tmp_path) == ([record], casts, calibration)
    for game in (1, "game-one", "game-"):
        assert timeline.timeline_for("s", game, 2, tmp_path)["counts"]["setup_casts"] == 3
    with pytest.raises(ValueError):
        timeline.timeline_for("s", "missing", 2, tmp_path)


@pytest.mark.skipif(not (common.derive_dir() / "rounds.jsonl.gz").exists(), reason="derived rounds unavailable")
def test_derived_round():
    rounds, casts, calibration = timeline.load_derive()
    grouped = {}
    for cast in casts:
        key = (str(cast["series_id"]), cast["game_id"], cast["round"])
        grouped.setdefault(key, []).append(cast)
    record = next(r for r in rounds if str(r["series_id"]) == "2972936" and
                  len(grouped.get((str(r["series_id"]), r["game_id"], r["round"]), [])) >= 2)
    result = timeline.build_timeline(record, grouped[(str(record["series_id"]), record["game_id"], record["round"])], calibration)
    assert len(result["standing"]) == 10
    assert all(0 <= c["t"] <= 25 and 0 <= c["u"] <= 1 and 0 <= c["v"] <= 1 for c in result["casts"])
    assert [c["t"] for c in result["casts"]] == sorted(c["t"] for c in result["casts"])