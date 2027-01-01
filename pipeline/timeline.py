"""Build Ghost Round timelines from reconstructed rounds and setup casts.

Each timeline combines freeze-time positions, early defender utility and a plant.
"""
from __future__ import annotations

import argparse
import gzip
import json
from collections import defaultdict
from pathlib import Path

from . import common


def build_timeline(round_rec: dict, casts: list[dict], calibration: dict) -> dict:
    meta = calibration["maps"][round_rec["map"]]
    transform = meta["uv"]

    def uv(x, y):
        if x is None or y is None:
            return None, None
        return (round(y * transform["x_multiplier"] + transform["x_scalar_to_add"], 4),
                round(x * transform["y_multiplier"] + transform["y_scalar_to_add"], 4))

    standing = []
    for pid, player in round_rec["players"].items():
        x, y = player["x"], player["y"]
        u, v = uv(x, y)
        standing.append({"player_id": pid, **{k: player[k] for k in
                         ("name", "team", "character", "side", "x", "y")}, "u": u, "v": v})
    standing.sort(key=lambda p: (p["side"] or "", p["name"] or ""))

    result_casts = []
    for cast in sorted((c for c in casts if 0 <= c["t"] <= common.SETUP_WINDOW_S),
                       key=lambda c: (c["t"], c["player_id"])):
        u, v = uv(cast["x"], cast["y"])
        result_casts.append({**{k: cast[k] for k in ("t", "player_id", "name")},
                             "team": cast["team_name"],
                             **{k: cast[k] for k in ("character", "ability", "kind", "slot", "x", "y")},
                             "u": u, "v": v,
                             "aim": {axis: cast["v" + axis] for axis in ("x", "y", "z")},
                             **{k: cast[k] for k in ("quality", "position_source", "precision")}})

    plant = None
    if round_rec["plant"] is not None:
        x, y = round_rec["plant"]["x"], round_rec["plant"]["y"]
        u, v = uv(x, y)
        sites = meta.get("anchors", {}).get("sites", {})
        site = min(sites, key=lambda s: (sites[s]["uv"][0] - u) ** 2 +
                   (sites[s]["uv"][1] - v) ** 2) if sites and u is not None else None
        plant = {"x": x, "y": y, "u": u, "v": v, "site": site}

    return {**{k: round_rec[k] for k in ("series_id", "game_id", "game_number", "round", "map",
                                         "started_at", "action_start")},
            "window_s": common.SETUP_WINDOW_S, "duration_s": common.SETUP_WINDOW_S,
            "teams": {tid: {k: team[k] for k in ("name", "side", "loadout")}
                      for tid, team in round_rec["teams"].items()},
            "standing": standing, "casts": result_casts, "plant": plant,
            "counts": {"standing": len(standing), "setup_casts": len(result_casts),
                       "placed": sum(c["kind"] == "placed" for c in result_casts),
                       "thrown": sum(c["kind"] == "thrown" for c in result_casts)}}


def load_derive(derive_dir=None) -> tuple[list[dict], list[dict], dict]:
    root = Path(derive_dir) if derive_dir is not None else common.derive_dir()
    def read_rows(name):
        with gzip.open(root / name, "rt", encoding="utf-8") as stream:
            return [json.loads(line) for line in stream]
    rounds = read_rows("rounds.jsonl.gz")
    casts = read_rows("setup_casts.jsonl.gz")
    with (root / "calibration.json").open(encoding="utf-8") as stream:
        calibration = json.load(stream)
    return rounds, casts, calibration


def _key(record):
    return str(record["series_id"]), record["game_id"], record["round"]


def timeline_for(series_id, game, round_no, derive_dir=None) -> dict:
    rounds, casts, calibration = load_derive(derive_dir)
    candidates = [r for r in rounds if str(r["series_id"]) == str(series_id) and r["round"] == round_no]
    if isinstance(game, int):
        matches = [r for r in candidates if r["game_number"] == game]
    else:
        matches = [r for r in candidates if r["game_id"] == game]
        if not matches:
            matches = [r for r in candidates if r["game_id"].startswith(game)]
    if len(matches) != 1:
        raise ValueError(f"Expected one matching round, found {len(matches)}")
    record = matches[0]
    return build_timeline(record, [c for c in casts if _key(c) == _key(record)], calibration)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--series")
    parser.add_argument("--game")
    parser.add_argument("--round", type=int)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--sample", type=int)
    parser.add_argument("--out-dir", type=Path)
    args = parser.parse_args()
    if args.sample is not None:
        if args.sample < 0 or args.series or args.game or args.round is not None or args.out:
            parser.error("--sample requires a nonnegative count and cannot be combined with single-round options")
        rounds, casts, calibration = load_derive()
        grouped = defaultdict(list)
        for cast in casts:
            if 0 <= cast["t"] <= common.SETUP_WINDOW_S:
                grouped[_key(cast)].append(cast)
        eligible = [r for r in rounds if len(grouped[_key(r)]) >= 2]
        selected, deferred, seen = [], [], set()
        for record in eligible:
            if record["map"] in seen:
                deferred.append(record)
            else:
                seen.add(record["map"])
                selected.append(record)
        out_dir = args.out_dir or common.derive_dir() / "ghost_rounds"
        out_dir.mkdir(parents=True, exist_ok=True)
        index = []
        for record in (selected + deferred)[:args.sample]:
            result = build_timeline(record, grouped[_key(record)], calibration)
            name = f'ghost_round_{record["series_id"]}_g{record["game_number"]}_r{record["round"]}.json'
            (out_dir / name).write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
            index.append({"file": name, **{k: record[k] for k in
                          ("series_id", "game_id", "game_number", "round", "map")},
                          "setup_casts": result["counts"]["setup_casts"]})
        (out_dir / "index.json").write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")
    else:
        if args.series is None or args.game is None or args.round is None or args.out_dir:
            parser.error("--series, --game and --round are required for a single timeline")
        game = int(args.game) if args.game.isdigit() else args.game
        result = timeline_for(args.series, game, args.round)
        print(f'Series {result["series_id"]}, game {result["game_number"]}, round {result["round"]}, '
              f'{result["map"]}: standing {result["counts"]["standing"]}, setup casts {result["counts"]["setup_casts"]}')
        if args.out:
            args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()