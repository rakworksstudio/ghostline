"""Unit tests for the confidence engine using synthetic observations."""
from __future__ import annotations

import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pipeline.confidence import assess, effective_sample_size, two_proportion_z, wilson_interval  # noqa: E402


def _observations(hits):
    return [
        {"hit": hit, "series_id": f"s{i % 4}", "game_id": f"g{i % 4}",
         "patch": "10.00", "precision": "high-5hz", "order": i}
        for i, hit in enumerate(hits)
    ]


def test_wilson_interval_known_values_and_boundaries():
    assert wilson_interval(5, 10) == pytest.approx((0.2366, 0.7634), abs=0.01)
    assert wilson_interval(0, 0) == (0.0, 1.0)
    assert wilson_interval(10, 10)[1] == 1.0
    assert wilson_interval(0, 10)[0] == 0.0


def test_wilson_interval_bounds_and_narrowing():
    intervals = [wilson_interval(n // 2, n) for n in (10, 100, 1000)]
    assert all(0.0 <= low <= high <= 1.0 for low, high in intervals)
    widths = [high - low for low, high in intervals]
    assert widths[0] > widths[1] > widths[2]
    for n in (1, 10, 100):
        for k in range(n + 1):
            low, high = wilson_interval(k, n)
            assert 0.0 <= low <= high <= 1.0


def test_two_proportion_z():
    z, p = two_proportion_z(5, 10, 10, 20)
    assert abs(z) < 1e-9
    assert p == 1.0
    z, p = two_proportion_z(9, 10, 1, 10)
    assert abs(z) > 1.96
    assert p < 0.05


def test_effective_sample_size():
    assert effective_sample_size([1.0] * 4) == 4
    weights = [1, 1, 0.5, 0.5]
    effective = effective_sample_size(weights)
    assert effective < len(weights)
    assert effective == pytest.approx(sum(weights) ** 2 / sum(w ** 2 for w in weights))
    assert effective_sample_size([]) == 0.0


def test_assess_strong_habit():
    observations = _observations(([True] * 7 + [False] * 3) * 2)
    result = assess(observations)
    assert result["verdict"] == "real_habit"
    assert result["is_habit"] is True
    assert result["share"] == 0.7
    assert result["wilson95"][0] > 0.4
    assert result["split_half"]["status"] == "stable"
    assert result["answer"].startswith("Real habit")


def test_assess_noise_and_no_data():
    result = assess(_observations([True, False, True]))
    assert result["verdict"] == "noise"
    assert "small_sample" in result["flags"]
    empty = assess([])
    assert empty["verdict"] == "no_data"
    assert empty["n"] == 0


def test_assess_single_match_concentration():
    observations = _observations(([True] * 5 + [False] * 5) * 2)
    for observation in observations:
        observation["series_id"] = "s1" if observation["hit"] else "s2"
    result = assess(observations)
    assert result["concentration"]["warning"] is True
    assert "single_match_concentration" in result["flags"]
    assert result["verdict"] == "mixed"


def test_assess_split_half_unstable():
    result = assess(_observations([True] * 10 + [False] * 10))
    assert result["split_half"]["status"] == "unstable"
    assert "split_half_unstable" in result["flags"]


def test_assess_precision_weighting():
    observations = _observations([True] * 6 + [False] * 4)
    high = assess(observations)
    assert high["precision_weighted_share"] == high["share"]
    assert high["effective_n"] == high["n"]
    for observation in observations[3:]:
        observation["precision"] = "low-1hz"
    mixed = assess(observations)
    assert mixed["precision_weighted_share"] == pytest.approx(4.5 / 6.5, abs=0.0001)
    assert mixed["precision_weighted_share"] > mixed["share"]
    assert mixed["effective_n"] < mixed["n"]
    assert mixed["precision"]["warning"] is True


def test_assess_patch_drift():
    observations = _observations([True] * 5 + [False] * 5)
    for observation in observations[5:]:
        observation["patch"] = "11.00"
    result = assess(observations)
    assert result["patch"]["drift"] is True
    assert "patch_drift" in result["flags"]


def test_assess_sorts_order_before_splitting():
    observations = _observations([True] * 19 + [False])
    for i, observation in enumerate(observations[:-1], start=2):
        observation["order"] = i
    observations[-1]["order"] = 1
    split = assess(observations)["split_half"]
    assert split["share_first"] == 0.9
    assert split["share_second"] == 1.0


def test_assess_is_deterministic():
    observations = _observations(([True] * 7 + [False] * 3) * 2)
    assert assess(observations) == assess(observations)