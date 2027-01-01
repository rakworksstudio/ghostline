"""Tests for pipeline/probe_rounds.py.

Unit tests run without data. Integration tests run only when STL_DATA_DIR has
the two probe series checked out (skipped otherwise).
"""
from __future__ import annotations

import importlib.util
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("probe_rounds", ROOT / "pipeline" / "probe_rounds.py")
probe = importlib.util.module_from_spec(spec)
sys.modules["probe_rounds"] = probe
spec.loader.exec_module(probe)

DATA = probe.DATA_DIR


def test_active_game_is_last_game():
    state = {"games": [{"id": "game-1", "map": {"name": "lotus"}}, {"id": "game-2", "map": {"name": "ascent"}}]}
    assert probe._active_game(state)["id"] == "game-2"


def test_setup_util_entries_have_kind():
    assert probe.SETUP_UTIL["trapwire"] == "placed"
    assert probe.SETUP_UTIL["nanoswarm"] == "thrown"


@pytest.mark.skipif(not (DATA / "val" / "events_2972936_grid.jsonl.zst").exists(), reason="probe series not checked out")
def test_probe_gc_2026_series():
    res = probe.analyse("2972936")
    assert res["games"] == 3
    assert res["rounds_reconstructed"] >= 50
    assert res["defender_setup_casts_le25s"] > 50
    assert 0 < res["median_cast_time_s"] < 10
    # every setup sample must be a defender cast inside the setup window
    for c in res["sample"]:
        assert c["side"] == "defender"
        assert c["ability"] in probe.SETUP_UTIL
        assert 0 <= c["t"] <= probe.SETUP_WINDOW_S
