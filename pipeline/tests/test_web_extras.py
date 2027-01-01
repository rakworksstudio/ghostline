"""Tests for the web extras: schematic map footprints and bounded Ghost Round excerpts."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from pipeline import build_pack, common, emit, ghost_samples, schematic  # noqa: E402


def _excerpt(setups=1, rounds=2, casts=2):
    standing = [["d", "omen", f"p{i}", 0.1, 0.2] for i in range(4)]
    cast_row = [0.5, "omen", "p0", "dark-cover", "placed", 0.3, 0.4, 0.0, 1.0,
                "low-1hz", "ok"]
    return {
        "v": 1,
        "notice": ghost_samples.NOTICE,
        "setups": [
            {"name": f"Setup {chr(65 + s)}", "label": "Omen smoke → A",
             "rounds": [
                 {"series_id": "1", "game_id": "g", "game_number": 1, "round": r + 1,
                  "standing": standing, "casts": [cast_row] * casts, "plant": [0.4, 0.5, "A"]}
                 for r in range(rounds)
             ]}
            for s in range(setups)
        ],
    }


def test_ghost_guard_accepts_bounded_excerpt_and_rejects_overflow():
    ok = _excerpt()
    assert emit.find_ghost_violations(ok) == []
    emit.validate_ghost_excerpt(ok)

    too_many_rounds = _excerpt(rounds=ghost_samples.MAX_ROUNDS_PER_SETUP + 1)
    assert emit.find_ghost_violations(too_many_rounds)

    too_many_setups = _excerpt(setups=emit.GHOST_MAX_SETUPS + 1)
    assert emit.find_ghost_violations(too_many_setups)

    raw = _excerpt()
    raw["setups"][0]["rounds"][0]["grid_event_id"] = "abc"
    assert emit.find_ghost_violations(raw)

    no_notice = _excerpt()
    no_notice["notice"] = "aggregate only"
    assert emit.find_ghost_violations(no_notice)

    wrong_row = _excerpt()
    wrong_row["setups"][0]["rounds"][0]["casts"][0] = [0.5, "omen"]
    assert emit.find_ghost_violations(wrong_row)

    with pytest.raises(ValueError):
        emit.validate_ghost_excerpt(too_many_rounds)


def test_footprint_of_synthetic_cloud_is_bounded_uv():
    pts = [(0.4 + 0.03 * (i % 5), 0.5 + 0.03 * (i // 5)) for i in range(25)]
    assert schematic.footprint([]) == []
    loops = schematic.footprint(pts)
    assert loops and all(len(lp) >= 3 for lp in loops)
    for lp in loops:
        for u, v in lp:
            assert 0.0 <= u <= 1.0 and 0.0 <= v <= 1.0


@pytest.mark.skipif(not (common.derive_dir() / "rounds.jsonl.gz").exists(),
                    reason="derived rounds unavailable")
def test_schematic_and_ghost_packs_on_real_derive(tmp_path):
    derive = common.derive_dir()
    geo = schematic.build_geometry(derive)
    assert len(geo["maps"]) >= 13
    assert emit.find_violations(geo) == []
    for name, m in geo["maps"].items():
        assert m["footprint"], f"{name} has no footprint"
        assert "A" in m["sites"]
        assert set(m["spawns"]) == {"defender", "attacker"}

    # one real card -> bounded ghost excerpt
    pack_root = common.REPO_ROOT / "web" / "public" / "packs"
    card_path = pack_root / "scout_cards" / "cloud9" / "lotus.json"
    if not card_path.exists():
        pytest.skip("web packs not built")
    card = json.loads(card_path.read_text(encoding="utf-8"))
    stats = ghost_samples.build_ghost_packs(tmp_path, {("cloud9", "lotus"): card}, derive_dir=derive)
    assert stats["files"] == 1
    out = json.loads((tmp_path / "ghost" / "cloud9" / "lotus.json").read_text(encoding="utf-8"))
    assert emit.find_ghost_violations(out) == []
    assert 1 <= len(out["setups"]) <= ghost_samples.MAX_SETUPS_PER_CARD
    for setup in out["setups"]:
        assert 1 <= setup["sampled_n"] <= ghost_samples.MAX_ROUNDS_PER_SETUP
        assert setup["rounds"][0]["medoid"] is True
        for rnd in setup["rounds"]:
            assert 1 <= len(rnd["casts"]) <= ghost_samples.MAX_CASTS_PER_ROUND
            assert len(rnd["standing"]) <= ghost_samples.MAX_STANDING
            t_values = [row[0] for row in rnd["casts"]]
            assert t_values == sorted(t_values)
            assert all(0.0 <= t <= out["window_s"] for t in t_values)
            assert all(-1.001 <= row[7] <= 1.001 and -1.001 <= row[8] <= 1.001
                       for row in rnd["casts"])
            if rnd["plant"]:
                assert rnd["plant"][2] in out.get("map_sites", ["A", "B", "C"]) or rnd["plant"][2]


def test_build_pack_writes_geometry_and_ghost(tmp_path):
    if not (common.derive_dir() / "rounds.jsonl.gz").exists():
        pytest.skip("derived rounds unavailable")
    derive = common.derive_dir()
    from pipeline import counter, playbook
    pb = playbook.build_playbook(team_ids=["79"], maps=["lotus"])
    ctr = counter.build_counter(playbook=pb, derive_dir=derive)
    result = build_pack.build(out_dir=tmp_path, derive_dir=derive, playbook=pb, counter=ctr)
    assert result["ghost_files"] == 1 and result["ghost_rounds"] >= 1
    assert (tmp_path / "maps_geometry.json").exists()
    assert (tmp_path / "ghost" / "cloud9" / "lotus.json").exists()
    geo = json.loads((tmp_path / "maps_geometry.json").read_text(encoding="utf-8"))
    assert emit.find_violations(geo) == []
