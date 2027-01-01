"""Bounded Ghost Round demo excerpts for the web app's Ghost Round viewer.

The Ghost Round viewer replays the first 25 s of a defensive round: where the
players stood at freeze time, when and where each setup ability was cast, the
cast facing vector and the plant site.  Aggregate packs cannot show that (they
carry only cluster centroids), so this module writes a **small, explicitly
bounded excerpt** of the GRID-derived data, which the starter-repo licence
allows for the submission::

    "You may include in your submission only the small excerpts of the Data
     reasonably necessary to demonstrate the Project." (LICENSE.md §4(b))

Bounds (enforced by :func:`pipeline.emit.validate_ghost_excerpt`):

* only the **top setups** already listed on a Scout Card (max 3 per team–map);
* at most **3 rounds per setup**: the cluster medoid + the two closest matching
  evidence rounds (a round selector needs more than one);
* per round: the 10 freeze-time standing rows and the defensive setup casts in
  the 0–25 s window (typically 1–5 rows), plus the plant UV if the round
  planted.  No event feed rows, no movement frames, no raw GRID keys.

Output: ``<out>/ghost/<team-slug>/<map>.json`` (one small file per team–map,
loaded on demand only when the Ghost Round viewer opens).

Tuple schema (compact on purpose — the excerpt is kept small):

* ``standing`` row: ``[side, agent, player, u, v]`` — side ``"d"`` (defender)
  or ``"a"`` (attacker); u, v in minimap UV (0..1, 4 decimals).
* ``casts`` row: ``[t, agent, player, ability, kind, u, v, aim_u, aim_v,
  precision, quality]`` — t in seconds after freeze time ends; ``kind`` is
  ``"placed"`` or ``"thrown"``; ``aim_u/aim_v`` is the unit facing vector in
  UV axes (launch direction, not a landing point); precision ``"low-1hz"``,
  ``"high-5hz"`` or ``"unknown"``; quality ``"ok"`` or a gap flag.
* ``plant``: ``[u, v, site]`` or ``null``.

Usage::

    python -m pipeline.ghost_samples --out web/public/packs
"""
from __future__ import annotations

import argparse
import gzip
import json
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import common, dataset, emit, playbook as playbook_mod

MAX_ROUNDS_PER_SETUP = 3
MAX_SETUPS_PER_CARD = 3
MAX_CASTS_PER_ROUND = 24
MAX_STANDING = 10
NOTICE = ("Small demo excerpt of GRID match data (starter-repo licence §4(b)): "
          "first-25 s defensive setup casts, freeze-time standing and plant UV for "
          "sampled evidence rounds only. No full feed rows are bundled.")

#: Short column notes kept inside each file so the schema travels with the data.
COLUMNS = {
    "standing": "[side(d|a), agent, player, u, v]",
    "casts": "[t_s, agent, player, ability, kind, u, v, aim_u, aim_v, precision, quality]",
    "plant": "[u, v, site] | null",
}


def _uv_transform(cal_map: dict):
    uv = cal_map["uv"]
    xm, xa = uv["x_multiplier"], uv["x_scalar_to_add"]
    ym, ya = uv["y_multiplier"], uv["y_scalar_to_add"]
    return xm, xa, ym, ya


def _nearest_site(u: float, v: float, sites: dict[str, list[float]]) -> str | None:
    if not sites:
        return None
    return min(sites, key=lambda s: (sites[s][0] - u) ** 2 + (sites[s][1] - v) ** 2)


def _load_rounds(derive_dir: Path) -> dict[tuple[str, str, int], dict]:
    rounds: dict[tuple[str, str, int], dict] = {}
    with gzip.open(derive_dir / "rounds.jsonl.gz", "rt", encoding="utf-8") as stream:
        for line in stream:
            r = json.loads(line)
            key = (str(r["series_id"]), str(r["game_id"]), int(r["round"]))
            rounds[key] = r
    return rounds


def _load_setup_casts(derive_dir: Path) -> dict[tuple[str, str, int], list[dict]]:
    casts: dict[tuple[str, str, int], list[dict]] = defaultdict(list)
    with gzip.open(derive_dir / "setup_casts.jsonl.gz", "rt", encoding="utf-8") as stream:
        for line in stream:
            c = json.loads(line)
            key = (str(c["series_id"]), str(c["game_id"]), int(c["round"]))
            casts[key].append(c)
    for rows in casts.values():
        rows.sort(key=lambda c: (c.get("t") or 0.0, str(c.get("player_id")), c.get("ability") or ""))
    return casts


def _round_excerpt(rec: dict, casts: list[dict], team_id: str, cal_map: dict,
                   sites: dict[str, list[float]], meta: dict) -> dict | None:
    xm, xa, ym, ya = _uv_transform(cal_map)

    def uv(x, y):
        return (round(y * xm + xa, 4), round(x * ym + ya, 4))

    standing = []
    for p in (rec.get("players") or {}).values():
        if p.get("x") is None or p.get("y") is None:
            continue
        u, v = uv(p["x"], p["y"])
        if not (0.0 <= u <= 1.0 and 0.0 <= v <= 1.0):
            continue
        standing.append([("d" if p.get("side") == "defender" else "a"),
                         (p.get("character") or "unknown").lower(),
                         p.get("name") or "?", u, v])
    standing.sort(key=lambda row: (row[0], row[1], row[2]))
    standing = standing[:MAX_STANDING]

    rows = []
    for c in casts:
        if str(c.get("team_id")) != str(team_id):
            continue
        t = float(c.get("t") or 0.0)
        if t < 0.0 or t > common.SETUP_WINDOW_S:
            continue
        u, v = uv(c["x"], c["y"])
        if not (0.0 <= u <= 1.0 and 0.0 <= v <= 1.0):
            continue
        # facing vector in UV axes: du ~ vy * x_multiplier, dv ~ vx * y_multiplier
        ax = float(c.get("vy") or 0.0) * xm
        ay = float(c.get("vx") or 0.0) * ym
        norm = (ax * ax + ay * ay) ** 0.5
        aim_u, aim_v = (round(ax / norm, 3), round(ay / norm, 3)) if norm > 1e-9 else (0.0, 0.0)
        quality = "ok" if c.get("quality") == "ok" else (c.get("quality") or "unknown")
        rows.append([round(t, 2), (c.get("character") or "unknown").lower(),
                     c.get("name") or "?", c.get("ability") or "unknown",
                     c.get("kind") or "placed", u, v, aim_u, aim_v,
                     c.get("precision") or "unknown", quality])
        if len(rows) >= MAX_CASTS_PER_ROUND:
            break

    plant = None
    if rec.get("plant") is not None:
        pu, pv = uv(rec["plant"]["x"], rec["plant"]["y"])
        plant = [pu, pv, _nearest_site(pu, pv, sites)]

    return {
        "series_id": str(rec["series_id"]),
        "game_id": str(rec["game_id"]),
        "game_number": rec.get("game_number"),
        "round": int(rec["round"]),
        "date": meta.get("date"),
        "event": meta.get("event"),
        "patch": meta.get("patch"),
        "precision": meta.get("precision"),
        "defender_won": meta.get("defender_won"),
        "plant_site": meta.get("plant_site") or (plant[2] if plant else None),
        "medoid": bool(meta.get("medoid")),
        "similarity": meta.get("similarity"),
        "standing": standing,
        "casts": rows,
        "plant": plant,
    }


def _pick_rounds(top_setup: dict) -> list[tuple[dict, dict]]:
    """Medoid first, then the two highest-similarity evidence rounds."""
    picked: list[tuple[dict, dict]] = []
    seen: set[tuple] = set()

    def key_of(ref: dict) -> tuple:
        return (str(ref.get("series_id")), str(ref.get("game_id")), int(ref.get("round")))

    medoid = top_setup.get("medoid")
    if medoid:
        picked.append((medoid, {"medoid": True, "similarity": None}))
        seen.add(key_of(medoid))
    others = sorted(top_setup.get("evidence_rounds") or [],
                    key=lambda r: (-(r.get("similarity") or 0.0), r.get("series_id") or "",
                                   r.get("round") or 0))
    for ref in others:
        if len(picked) >= MAX_ROUNDS_PER_SETUP:
            break
        k = key_of(ref)
        if k in seen:
            continue
        picked.append((ref, {"medoid": False, "similarity": ref.get("similarity")}))
        seen.add(k)
    return picked


def build_for_card(card: dict, team_slug: str, rounds: dict, casts: dict,
                   calibration: dict, ability_labels: dict[str, str]) -> tuple[str, dict]:
    map_name = card["map"]
    cal_map = calibration["maps"][map_name]
    sites = {s: [round(v["uv"][0], 4), round(v["uv"][1], 4)]
             for s, v in sorted(((cal_map.get("anchors") or {}).get("sites") or {}).items())
             if v.get("uv")}
    team_id = str(card["team"]["id"])
    setups_out = []
    used_abilities: dict[str, str] = {}
    for top in (card.get("top_setups") or [])[:MAX_SETUPS_PER_CARD]:
        out_rounds = []
        for ref, meta in _pick_rounds(top):
            key = (str(ref["series_id"]), str(ref["game_id"]), int(ref["round"]))
            rec = rounds.get(key)
            if rec is None:
                continue
            info = dict(ref)
            info.update(meta)
            excerpt = _round_excerpt(rec, casts.get(key, []), team_id, cal_map, sites, info)
            if excerpt is None or not excerpt["casts"]:
                continue
            for row in excerpt["casts"]:
                ab = row[3]
                used_abilities[ab] = ability_labels.get(ab, ab.replace("-", " ").title())
            out_rounds.append(excerpt)
        if not out_rounds:
            continue
        setups_out.append({
            "name": top["name"],
            "label": top["label"],
            "evidence_n": top.get("n", len(top.get("evidence_rounds") or [])),
            "sampled_n": len(out_rounds),
            "rounds": out_rounds,
        })
    payload = {
        "v": 1,
        "notice": NOTICE,
        "columns": COLUMNS,
        "team": card["team"]["name"],
        "team_slug": team_slug,
        "team_id": team_id,
        "map": map_name,
        "map_display": card.get("map_display") or map_name.title(),
        "window_s": common.SETUP_WINDOW_S,
        "max_rounds_per_setup": MAX_ROUNDS_PER_SETUP,
        "ability_labels": dict(sorted(used_abilities.items())),
        "setups": setups_out,
    }
    return f"ghost/{team_slug}/{map_name}.json", payload


def build_ghost_packs(out_dir: Path, cards: dict[tuple[str, str], dict], *,
                      derive_dir: Path | None = None,
                      calibration: dict | None = None) -> dict[str, Any]:
    """Write ``ghost/<slug>/<map>.json`` for every card in ``cards``.

    ``cards`` maps ``(team_slug, map) -> scout card``.  Returns stats.
    """
    t0 = time.time()
    out_dir = Path(out_dir)
    derive_dir = Path(derive_dir) if derive_dir is not None else common.derive_dir()
    calibration = calibration if calibration is not None else dataset.load_calibration(derive_dir)
    rounds = _load_rounds(derive_dir)
    casts = _load_setup_casts(derive_dir)
    written = 0
    bytes_total = 0
    rounds_total = 0
    files: list[str] = []
    for (slug, map_name), card in sorted(cards.items()):
        rel, payload = build_for_card(card, slug, rounds, casts, calibration,
                                      playbook_mod.ABILITY_LABEL)
        if not payload["setups"]:
            continue
        written_bytes = emit.write_ghost_excerpt(out_dir / rel, payload)
        bytes_total += written_bytes
        rounds_total += sum(s["sampled_n"] for s in payload["setups"])
        written += 1
        files.append(rel)
    return {
        "files": written, "rounds": rounds_total, "bytes": bytes_total,
        "mb": round(bytes_total / 1e6, 2), "seconds": round(time.time() - t0, 1),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Build bounded Ghost Round demo excerpts")
    ap.add_argument("--out", default=str(common.REPO_ROOT / "web" / "public" / "packs"))
    ap.add_argument("--derive", default=None)
    args = ap.parse_args(argv)
    out_dir = Path(args.out)
    index = json.loads((out_dir / "index.json").read_text(encoding="utf-8"))
    cards: dict[tuple[str, str], dict] = {}
    for team in index["teams"]:
        for map_name, summary in team["maps"].items():
            card_path = out_dir / summary["href"]
            if card_path.exists():
                cards[(team["slug"], map_name)] = json.loads(card_path.read_text(encoding="utf-8"))
    stats = build_ghost_packs(out_dir, cards, derive_dir=args.derive)
    stats["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    print(json.dumps(stats, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
