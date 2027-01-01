#!/usr/bin/env python3
"""Day-0 feasibility probe for GHOSTLINE (Cloud9 x JetBrains Sky's The Limit 2026).

Reads one VALORANT series feed (`val/events_{sid}_grid.jsonl.zst`) plus its ability
supplement (`val-ability-supplements/{sid}.jsonl.zst`) from the official GRID
starter data repo and answers, with real data:

  1. Can we rebuild round context (map, round, side, buy value) from the feed?
  2. Can we attach every ability cast (position + aim + time) to that round?
  3. How many *defensive setup-phase* casts (placeable utility in the first
     seconds of action) does that give us per map, and how early are they cast?

Nothing here is committed data: output goes to the derived dir (git-ignored).
Usage:
    STL_DATA_DIR=../stl-hackathon-2026-grid-starter \
        python pipeline/probe_rounds.py 2972936 2819690
"""
from __future__ import annotations

import collections
import csv
import json
import os
import pathlib
import statistics
import sys
import time
from datetime import datetime

import zstandard as zstd

DEFAULT_DATA_DIR = pathlib.Path(__file__).resolve().parents[2] / "stl-hackathon-2026-grid-starter"
DATA_DIR = pathlib.Path(os.environ.get("STL_DATA_DIR", DEFAULT_DATA_DIR))
OUT_DIR = pathlib.Path(os.environ.get("GHOSTLINE_DERIVE_DIR", pathlib.Path(__file__).resolve().parents[1] / ".derive"))

# Placeable / pre-round setup utility we want to reconstruct (GRID ability ids).
# "placed" = sits where the caster stands / right in front;
# "thrown" = travels, so the cast origin is only the launch point.
SETUP_UTIL = {
    # Cypher
    "trapwire": "placed", "cyber-cage": "placed", "spycam": "placed",
    # Killjoy
    "alarmbot": "placed", "turret": "placed", "nanoswarm": "thrown",
    # Vyse
    "arc-rose": "placed", "shear": "placed", "razorvine": "thrown",
    # Chamber / Deadlock / Sage
    "trademark": "placed", "sonic-sensor": "placed", "gravnet": "thrown",
    "barrier-mesh": "placed", "barrier-orb": "placed",
    # Info / stall set-ups
    "recon-bolt": "thrown", "owl-drone": "thrown", "haunt": "thrown",
    "cove": "placed", "toxic-screen": "placed", "high-tide": "placed", "dark-cover": "placed",
}
SETUP_WINDOW_S = 25.0  # seconds after freeze time ends



def _active_game(series_state: dict) -> dict:
    """A full state lists every game played so far in the series; the live game is the last."""
    return series_state["games"][-1]


def parse_ts(s: str) -> float:
    return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def load_rosters(series_id: str) -> dict[tuple[str, str], str]:
    out = {}
    with open(DATA_DIR / "meta/rosters.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["title"] == "val" and r["series_id"] == series_id:
                out[(r["game_id"], r["player_id"])] = r["character_name"]
    return out


def read_feed(series_id: str, rosters: dict) -> dict:
    """Stream the feed once; keep only what round reconstruction needs."""
    rounds: dict[tuple[str, int], dict] = {}
    event_round: dict[str, tuple[str, int]] = {}
    game_map: dict[str, str] = {}
    cur_game = None
    cur_round = None

    path = DATA_DIR / f"val/events_{series_id}_grid.jsonl.zst"
    with zstd.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            env = json.loads(line)
            for e in env["events"]:
                t = e["type"]
                if t in ("game-started-round", "round-started-freezetime") and e.get("includesFullState"):
                    g = _active_game(e["seriesState"])
                    cur_game = g["id"]
                    game_map[cur_game] = g["map"]["name"]
                    if t == "round-started-freezetime":
                        # the round number lives on the actor (round), not on the game
                        cur_round = int(e["actor"]["state"]["sequenceNumber"])
                        r = rounds.setdefault((cur_game, cur_round), {})
                        r.setdefault("map", g["map"]["name"])
                        r.setdefault("bounds", g["map"]["bounds"])
                        r.setdefault("chars", {})
                        r.setdefault("player_side", {})
                        r.setdefault("player_team", {})
                        for team in g["teams"]:
                            for p in team["players"]:
                                r["chars"][p["id"]] = p["character"]["name"]
                                r["player_side"][p["id"]] = team["side"]
                                r["player_team"][p["id"]] = (team["id"], team["name"])
                    else:
                        cur_round = None
                elif t == "round-ended-freezetime":
                    r = rounds.setdefault((cur_game, cur_round), {})
                    r["action_start"] = parse_ts(env["occurredAt"])
                    g = _active_game(e["seriesState"])
                    r["teams"] = {}
                    for team in g["teams"]:
                        r["teams"][team["id"]] = {
                            "name": team.get("name"), "side": team.get("side"),
                            "money": team.get("money"), "loadout": team.get("loadoutValue"),
                        }
                elif t == "team-won-round":
                    if cur_round is not None:
                        rounds.setdefault((cur_game, cur_round), {})["winner"] = e.get("actor", {}).get("id")
                elif t == "player-completed-plantBomb":
                    if cur_round is not None:
                        r = rounds.setdefault((cur_game, cur_round), {})
                        pos = ((e.get("actor") or {}).get("state") or {}).get("game", {}).get("position")
                        if pos and "plant_pos" not in r:
                            r["plant_pos"] = pos
                elif t == "player-used-ability":
                    ev_id = e.get("id")
                    if ev_id and cur_round is not None:
                        event_round[ev_id] = (cur_game, cur_round)
    return {"rounds": rounds, "event_round": event_round, "game_map": game_map, "rosters": rosters}


def read_supplement(series_id: str, ctx: dict) -> list[dict]:
    casts = []
    path = DATA_DIR / f"val-ability-supplements/{series_id}.jsonl.zst"
    with zstd.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            rec = json.loads(line)
            if not rec.get("in_grid"):
                continue
            key = ctx["event_round"].get(rec["grid_event_id"])
            if key is None:
                continue
            r = ctx["rounds"].get(key)
            if not r or "action_start" not in r or not r.get("teams"):
                continue
            dt = parse_ts(rec["occurred_at"]) - r["action_start"]
            interp = rec.get("interpolated") or {}
            pos = interp.get("position") or {}
            view = interp.get("view") or {}
            team = r.get("player_team", {}).get(rec["player_id"], (None, None))
            casts.append({
                "series_id": series_id, "game_id": rec["game_id"], "round": key[1],
                "map": r["map"], "player_id": rec["player_id"],
                "character": r["chars"].get(rec["player_id"]) or ctx["rosters"].get((rec["game_id"], rec["player_id"])),
                "ability": rec["ability"], "slot": rec["slot"], "quality": rec["quality"],
                "t": round(dt, 2), "x": pos.get("x"), "y": pos.get("y"), "z": pos.get("z"),
                "vx": view.get("x"), "vy": view.get("y"), "vz": view.get("z"),
                "side": r.get("player_side", {}).get(rec["player_id"]),
                "team_id": team[0], "team_name": team[1],
            })
    return casts


def analyse(series_id: str) -> dict:
    t0 = time.time()
    rosters = load_rosters(series_id)
    ctx = read_feed(series_id, rosters)
    rounds = ctx["rounds"]
    casts = read_supplement(series_id, ctx)

    setup = [c for c in casts if c["side"] == "defender" and c["ability"] in SETUP_UTIL and 0 <= c["t"] <= SETUP_WINDOW_S]
    all_def = [c for c in casts if c["side"] == "defender"]

    by_map_round = collections.defaultdict(lambda: {"rounds": 0, "setup_casts": 0, "rounds_with_setup": 0})
    rounds_with = collections.defaultdict(set)
    for c in setup:
        rounds_with[c["map"]].add((c["game_id"], c["round"]))
    for (gid, rnd), r in rounds.items():
        if "action_start" not in r or not r.get("teams"):
            continue
        m = r["map"]
        by_map_round[m]["rounds"] += 1
        if (gid, rnd) in rounds_with[m]:
            by_map_round[m]["rounds_with_setup"] += 1
    for c in setup:
        by_map_round[c["map"]]["setup_casts"] += 1

    ab = collections.Counter((c["character"], c["ability"]) for c in setup)
    early = [c["t"] for c in setup]
    result = {
        "series_id": series_id,
        "seconds_to_process": round(time.time() - t0, 1),
        "games": len(ctx["game_map"]), "maps": sorted(set(ctx["game_map"].values())),
        "rounds_reconstructed": sum(1 for r in rounds.values() if "action_start" in r and r.get("teams")),
        "casts_in_grid": len(casts), "defender_casts": len(all_def),
        "defender_setup_casts_le25s": len(setup),
        "setup_by_map": dict(by_map_round),
        "top_setup_abilities": [f"{k[0]}:{k[1]} x{v}" for k, v in ab.most_common(15)],
        "median_cast_time_s": round(statistics.median(early), 1) if early else None,
        "p90_cast_time_s": round(sorted(early)[int(len(early) * 0.9)], 1) if early else None,
        "sample": setup[:5],
    }
    return result


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for sid in argv:
        res = analyse(sid)
        out = OUT_DIR / f"probe_{sid}.json"
        out.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
        brief = {k: v for k, v in res.items() if k != "sample"}
        print(json.dumps(brief, ensure_ascii=False, indent=1))
        print(f"-> wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
