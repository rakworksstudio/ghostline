"""Build the GHOSTLINE static web packs from derived aggregates (Day 3-5).

Reads ``.derive/`` (git-ignored) and writes **aggregates only** into
``web/public/packs/``:

* ``index.json``                       — pool, maps, team list and card index
* ``scout_cards/<team>/<map>.json``    — one printable Scout Card per (team, map)
* ``selfscout.json``                   — Cloud9 / Cloud9 GC Self-Scout Mirror index

Every file passes :func:`pipeline.emit.validate_aggregate` before it is written
(no raw GRID rows, no per-cast records).

Usage::

    python -m pipeline.build_pack --out web/public/packs
"""
from __future__ import annotations

import argparse
import json
import re
import time
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import (common, counter as counter_mod, dataset, emit, ghost_samples,
               playbook as playbook_mod, schematic)

DEFAULT_OUT = common.REPO_ROOT / "web" / "public" / "packs"


def slugify(name: str) -> str:
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_name.lower()).strip("-")
    return slug or "team"


def _unique_slugs(teams: dict[str, dict]) -> dict[str, str]:
    slugs: dict[str, str] = {}
    used: dict[str, str] = {}
    for tid, team in teams.items():
        base = slugify(team["name"])
        slug = base
        if slug in used and used[slug] != tid:
            slug = f"{base}-{tid}"
        used[slug] = tid
        slugs[tid] = slug
    return slugs


def _map_meta(calibration: dict) -> dict:
    out = {}
    for map_name, meta in sorted((calibration.get("maps") or {}).items()):
        out[map_name] = {
            "display_name": meta.get("display_name") or map_name.title(),
            "uv": meta.get("uv"),
            "sites": {s: {"uv": v.get("uv")} for s, v in
                      ((meta.get("anchors") or {}).get("sites") or {}).items()},
            "spawns": {s: {"uv": v.get("uv")} for s, v in
                       ((meta.get("anchors") or {}).get("spawns") or {}).items()},
        }
    return out


def _pool_numbers(derive_dir) -> dict:
    summary_path = Path(derive_dir) / "summary.json"
    if not summary_path.exists():
        return {}
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    return {k: summary.get(k) for k in (
        "series_processed", "games", "rounds", "rounds_with_plant",
        "rounds_with_setup_casts", "setup_casts", "setup_casts_by_kind",
        "setup_casts_by_precision", "setup_cast_time_s", "validation")}


def build(out_dir=None, derive_dir=None, playbook: dict | None = None,
          counter: dict | None = None, calibration: dict | None = None,
          extras: bool = True) -> dict:
    t0 = time.time()
    out_root = Path(out_dir) if out_dir is not None else DEFAULT_OUT
    derive_dir = Path(derive_dir) if derive_dir is not None else common.derive_dir()
    calibration = calibration if calibration is not None else dataset.load_calibration(derive_dir)
    playbook = playbook if playbook is not None else playbook_mod.build_playbook(derive_dir=derive_dir)
    counter = counter if counter is not None else counter_mod.build_counter(
        playbook=playbook, derive_dir=derive_dir)

    teams = counter.get("teams") or {}
    slugs = _unique_slugs(teams)
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    total_bytes = 0
    card_count = 0
    self_scout_cards = 0
    largest_card = (0, None)
    index_teams: list[dict] = []
    selfscout_index: list[dict] = []
    cards_written: dict[tuple[str, str], dict] = {}

    for tid, team_obj in teams.items():
        slug = slugs[tid]
        name = team_obj["name"]
        maps_index: dict[str, dict] = {}
        mirror_maps: list[dict] = []
        for map_name, entry in (team_obj.get("maps") or {}).items():
            card = entry["scout_card"]
            card_path = out_root / "scout_cards" / slug / f"{map_name}.json"
            written = emit.write_pack(card_path, card)
            cards_written[(slug, map_name)] = card
            total_bytes += written
            card_count += 1
            if card.get("self_scout"):
                self_scout_cards += 1
            if written > largest_card[0]:
                largest_card = (written, str(card_path))
            top = (card.get("top_setups") or [None])[0]
            summary = {
                "href": f"scout_cards/{slug}/{map_name}.json",
                "map": map_name,
                "map_display": card.get("map_display"),
                "defense_rounds": card["scope"]["defense_rounds"],
                "rounds_with_setup": card["scope"]["rounds_with_setup"],
                "series_n": card["scope"]["series_n"],
                "top_setup": None if not top else {
                    "name": top["name"], "label": top["label"], "n": top["n"],
                    "frequency": top["frequency"], "series_spread": top["series_spread"],
                    "verdict": top["confidence"]["verdict"],
                    "wilson95": top["confidence"]["wilson95"],
                },
                "recommended_site": card.get("recommended_site"),
                "recommended_reason": card.get("recommended_reason"),
                "self_scout": bool(card.get("self_scout")),
                "headline": card.get("headline"),
            }
            maps_index[map_name] = summary
            if card.get("self_scout"):
                mirror_maps.append({"map": map_name, "href": summary["href"],
                                    "headline": summary["headline"],
                                    "top_setup": summary["top_setup"]})
        index_teams.append({
            "id": tid, "name": name, "slug": slug,
            "self_scout": bool(mirror_maps),
            "maps": maps_index,
        })
        if mirror_maps:
            selfscout_index.append({"id": tid, "name": name, "slug": slug,
                                    "maps": mirror_maps})

    index = {
        "generated_at": generated_at,
        "project": "GHOSTLINE",
        "source": "GRID VALORANT starter repo (VCT Americas 2025 + Game Changers NA 2026)",
        "pool": _pool_numbers(derive_dir),
        "maps": _map_meta(calibration),
        "teams": index_teams,
        "counts": {
            "teams": len(index_teams),
            "cards": card_count,
            "self_scout_cards": self_scout_cards,
            "teams_with_self_scout": len(selfscout_index),
        },
        "method": {
            "playbook": playbook.get("method"),
            "counter": counter.get("method"),
        },
    }
    total_bytes += emit.write_pack(out_root / "index.json", index)
    total_bytes += emit.write_pack(out_root / "selfscout.json", {
        "generated_at": generated_at,
        "description": "Cloud9 / Cloud9 GC Self-Scout Mirror cards — the same "
                       "Counter-Strat Compiler run on our own defence.",
        "teams": selfscout_index,
    })

    extras_stats: dict = {}
    if extras:
        # Data-derived schematic footprints + bounded Ghost Round demo excerpts
        # (see pipeline/schematic.py and pipeline/ghost_samples.py).
        geo = schematic.build_geometry(derive_dir, calibration=calibration)
        geo_bytes = emit.write_pack(out_root / "maps_geometry.json", geo)
        ghost_stats = ghost_samples.build_ghost_packs(
            out_root, cards_written, derive_dir=derive_dir, calibration=calibration)
        extras_stats = {
            "schematic_maps": len(geo["maps"]), "schematic_bytes": geo_bytes,
            "ghost_files": ghost_stats["files"], "ghost_rounds": ghost_stats["rounds"],
            "ghost_bytes": ghost_stats["bytes"],
        }
        total_bytes += geo_bytes + ghost_stats["bytes"]

    return {
        "out_dir": str(out_root),
        "generated_at": generated_at,
        "teams": len(index_teams),
        "cards": card_count,
        "self_scout_cards": self_scout_cards,
        "teams_with_self_scout": len(selfscout_index),
        "total_bytes": total_bytes,
        "total_mb": round(total_bytes / 1e6, 2),
        "largest_card_bytes": largest_card[0],
        "largest_card_path": largest_card[1],
        "seconds": round(time.time() - t0, 1),
        **extras_stats,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Build GHOSTLINE aggregate web packs")
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--derive", default=None)
    ap.add_argument("--no-extras", action="store_true",
                    help="skip schematic footprints and Ghost Round excerpts")
    args = ap.parse_args(argv)
    result = build(out_dir=args.out, derive_dir=args.derive, extras=not args.no_extras)
    print(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
