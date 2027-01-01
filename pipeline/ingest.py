"""Day 1 ingest: select the VALORANT/GC series pool and build ``.derive/index.json``.

Pool (PLAN.md 4.1): the six events of VCT Americas 2025 (Kickoff / Stage 1 /
Stage 2) and Game Changers NA 2026 (Kickoff / Split 1 / Split 2). That covers
Cloud9 (19 series), Cloud9 GC (9 series) and all of their opponents.

A series is *valid* when every game in ``meta/games.csv`` has
``session_valid == True``. Invalid series are excluded from analysis (AGENTS.md)
but stay listed in the index with the reason.

The index holds identifiers and metadata only (series ids, game ids, maps,
patches, team names, counts). It is written to the git-ignored ``.derive/``.
"""
from __future__ import annotations

import collections
import json
import pathlib
from datetime import datetime, timezone
from typing import Any

from . import common


def _as_int(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def build_pool() -> dict[str, Any]:
    """Join ``val/series.csv`` and ``meta/games.csv`` into the analysis pool."""
    series_rows = {
        r["series_id"]: r for r in common.read_series_csv() if r["event"] in common.POOL_EVENTS
    }
    games_by_series: dict[str, list[dict[str, str]]] = collections.defaultdict(list)
    for g in common.read_meta_csv("games.csv"):
        if g["title"] == "val" and g["series_id"] in series_rows:
            games_by_series[g["series_id"]].append(g)

    series_list: list[dict[str, Any]] = []
    for sid in sorted(series_rows):
        row = series_rows[sid]
        games = sorted(games_by_series.get(sid, []), key=lambda g: _as_int(g["game_number"]) or 0)
        valid = bool(games) and all(g["session_valid"] == "True" for g in games)
        series_list.append({
            "series_id": sid,
            "event": row["event"],
            "stage": row["stage"],
            "scheduled_start": row["scheduled_start"],
            "teams": row["teams"],
            "valid": valid,
            "n_games": len(games),
            "games": [
                {
                    "game_id": g["game_id"],
                    "game_number": _as_int(g["game_number"]),
                    "map": g["map"],
                    "patch": g["patch"],
                    "winner_team_id": g["winner_team_id"],
                    "team1_id": g["team1_id"], "team1_name": g["team1_name"],
                    "team1_score": _as_int(g["team1_score"]),
                    "team2_id": g["team2_id"], "team2_name": g["team2_name"],
                    "team2_score": _as_int(g["team2_score"]),
                    "session": _as_int(g["session"]),
                    "session_valid": g["session_valid"] == "True",
                    "started_at": g["started_at"],
                }
                for g in games
            ],
        })
    return {"events": list(common.POOL_EVENTS), "series": series_list}


def summarise_pool(pool: dict[str, Any]) -> dict[str, Any]:
    """Aggregate counts for the index (no per-event rows)."""
    series = pool["series"]
    valid = [s for s in series if s["valid"]]
    invalid = [s["series_id"] for s in series if not s["valid"]]

    games = [g for s in valid for g in s["games"]]
    maps: dict[str, dict[str, int]] = {}
    teams: dict[str, dict[str, Any]] = {}
    events: dict[str, dict[str, int]] = {}
    patches: dict[str, int] = {}
    rounds_expected = 0

    for s in valid:
        ev = events.setdefault(s["event"], {"series": 0, "games": 0})
        ev["series"] += 1
        ev["games"] += len(s["games"])
        for g in s["games"]:
            m = maps.setdefault(g["map"], {"games": 0, "rounds_expected": 0})
            m["games"] += 1
            rounds = (g["team1_score"] or 0) + (g["team2_score"] or 0)
            m["rounds_expected"] += rounds
            rounds_expected += rounds
            patches[g["patch"]] = patches.get(g["patch"], 0) + 1
            for tid_key, name_key in (("team1_id", "team1_name"), ("team2_id", "team2_name")):
                t = teams.setdefault(g[name_key], {"team_id": g[tid_key], "games": 0, "series": set()})
                t["games"] += 1
                t["series"].add(s["series_id"])

    for t in teams.values():
        t["series"] = len(t["series"])
        t["cloud9"] = t["team_id"] in ("79", "3429")  # Cloud9 (VAL), Cloud9 GC

    starts = sorted(g["started_at"] for g in games)
    return {
        "series_pool": len(series),
        "series_valid": len(valid),
        "series_excluded_invalid": len(invalid),
        "excluded_series_ids": invalid,
        "games_valid": len(games),
        "games_excluded_invalid": sum(len(s["games"]) for s in series if not s["valid"]),
        "rounds_expected": rounds_expected,
        "maps": dict(sorted(maps.items(), key=lambda kv: -kv[1]["games"])),
        "teams": dict(sorted(teams.items(), key=lambda kv: -kv[1]["games"])),
        "events": events,
        "patches": dict(sorted(patches.items(), key=lambda kv: -kv[1])),
        "date_window": {"first_game_start": starts[0] if starts else None, "last_game_start": starts[-1] if starts else None},
    }


def build_index(derive: pathlib.Path | None = None) -> dict[str, Any]:
    """Build and write ``.derive/index.json``; returns the index document."""
    derive = derive or common.derive_dir()
    derive.mkdir(parents=True, exist_ok=True)
    pool = build_pool()
    index = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "pool_rule": "event in POOL_EVENTS (VCT Americas 2025 + Game Changers NA 2026)",
        "pool": pool,
        "summary": summarise_pool(pool),
    }
    (derive / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")
    return index


def valid_series_ids(index: dict[str, Any]) -> list[str]:
    return [s["series_id"] for s in index["pool"]["series"] if s["valid"]]


def meta_games_for(index: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    """series_id -> meta game rows (from the index, valid series only)."""
    return {s["series_id"]: s["games"] for s in index["pool"]["series"] if s["valid"]}


if __name__ == "__main__":
    idx = build_index()
    s = idx["summary"]
    print(json.dumps({k: s[k] for k in (
        "series_pool", "series_valid", "series_excluded_invalid", "games_valid",
        "games_excluded_invalid", "rounds_expected", "date_window")}, indent=1))
    print("maps:", json.dumps(s["maps"]))
    print("excluded:", s["excluded_series_ids"])
