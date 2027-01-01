"""Shared loaders and metadata helpers for the Day 3-5 aggregate engines.

Everything here reads the git-ignored ``.derive/`` directory produced by Day 1-2
(``rounds.jsonl.gz``, ``setup_casts.jsonl.gz``, ``calibration.json``,
``index.json``, ``series_stats.json`` and the optional
``attack_casts.jsonl.gz``).  Nothing in this module ever writes to the repo.
"""
from __future__ import annotations

import gzip
import json
from pathlib import Path
from typing import Any

from . import common


def round_key(rec: dict) -> tuple[str, str, int]:
    """Canonical key of a round/cast row: (series_id, game_id, round)."""
    return str(rec["series_id"]), str(rec["game_id"]), int(rec["round"])


def _read_jsonl_gz(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def _read_json(path: Path, default: Any = None) -> Any:
    if not path.exists():
        return default
    with path.open(encoding="utf-8") as stream:
        return json.load(stream)


def load_rounds(derive_dir=None) -> list[dict]:
    root = Path(derive_dir) if derive_dir is not None else common.derive_dir()
    return _read_jsonl_gz(root / "rounds.jsonl.gz")


def load_casts(derive_dir=None) -> list[dict]:
    root = Path(derive_dir) if derive_dir is not None else common.derive_dir()
    return _read_jsonl_gz(root / "setup_casts.jsonl.gz")


def load_attack_casts(derive_dir=None) -> list[dict]:
    """Attacker-side entry/clear casts in 0..CLEAR_WINDOW_S (optional artifact)."""
    root = Path(derive_dir) if derive_dir is not None else common.derive_dir()
    return _read_jsonl_gz(root / "attack_casts.jsonl.gz")


def load_calibration(derive_dir=None) -> dict:
    root = Path(derive_dir) if derive_dir is not None else common.derive_dir()
    return _read_json(root / "calibration.json", default={"maps": {}})


def load_index(derive_dir=None) -> dict:
    root = Path(derive_dir) if derive_dir is not None else common.derive_dir()
    return _read_json(root / "index.json", default={"pool": {"series": []}})


def load_series_stats(derive_dir=None) -> dict[str, dict]:
    root = Path(derive_dir) if derive_dir is not None else common.derive_dir()
    rows = _read_json(root / "series_stats.json", default=[])
    return {str(row["series_id"]): row for row in rows}


# --------------------------------------------------------------- metadata maps
def patch_key(patch: str | None) -> tuple[int, ...]:
    """Sortable key for a patch string such as ``"10.07"`` -> (10, 7)."""
    if not patch:
        return (0,)
    parts = []
    for part in str(patch).split("."):
        try:
            parts.append(int(part))
        except ValueError:
            parts.append(0)
    return tuple(parts) or (0,)


def series_meta(index: dict) -> dict[str, dict]:
    """series_id -> {event, stage, scheduled_start, teams, games{game_id: ...}}."""
    out: dict[str, dict] = {}
    for series in (index.get("pool") or {}).get("series") or []:
        sid = str(series["series_id"])
        games = {}
        for game in series.get("games") or []:
            games[str(game["game_id"])] = {
                "game_number": game.get("game_number"),
                "map": game.get("map"),
                "patch": game.get("patch"),
                "started_at": game.get("started_at"),
                "team1_id": str(game.get("team1_id")),
                "team1_name": game.get("team1_name"),
                "team2_id": str(game.get("team2_id")),
                "team2_name": game.get("team2_name"),
            }
        out[sid] = {
            "series_id": sid,
            "event": series.get("event"),
            "stage": series.get("stage"),
            "scheduled_start": series.get("scheduled_start"),
            "teams": series.get("teams"),
            "valid": series.get("valid"),
            "games": games,
        }
    return out


def game_meta(index: dict) -> dict[str, dict]:
    """game_id -> {series_id, event, patch, started_at, team1..., team2...}."""
    out: dict[str, dict] = {}
    for sid, sm in series_meta(index).items():
        for gid, gm in sm["games"].items():
            out[gid] = {"series_id": sid, "event": sm["event"], "stage": sm["stage"],
                        **gm}
    return out


def round_order(rec: dict) -> tuple:
    """Chronological sort key for a reconstructed round."""
    return (rec.get("started_ts") or 0.0, str(rec.get("series_id")),
            rec.get("game_number") or 0, rec.get("round") or 0)


def uv_from_xy(x: float | None, y: float | None, uv: dict) -> tuple[float | None, float | None]:
    """GRID centimetres -> minimap UV (axes swapped: u <- world_y, v <- world_x)."""
    if x is None or y is None:
        return None, None
    return (y * uv["x_multiplier"] + uv["x_scalar_to_add"],
            x * uv["y_multiplier"] + uv["y_scalar_to_add"])


def xy_from_uv(u: float, v: float, uv: dict) -> tuple[float, float]:
    """Inverse of :func:`uv_from_xy` -> (x, y) in GRID centimetres."""
    y = (u - uv["x_scalar_to_add"]) / uv["x_multiplier"]
    x = (v - uv["y_scalar_to_add"]) / uv["y_multiplier"]
    return x, y


def site_anchors(calibration: dict, map_name: str) -> dict[str, dict]:
    """Site anchors (name -> {uv:[u,v], grid:[x,y], ...}) for a map."""
    meta = (calibration.get("maps") or {}).get(map_name) or {}
    return ((meta.get("anchors") or {}).get("sites")) or {}


def spawn_anchor(calibration: dict, map_name: str, side: str = "attacker") -> list[float] | None:
    meta = (calibration.get("maps") or {}).get(map_name) or {}
    spawn = ((meta.get("anchors") or {}).get("spawns") or {}).get(side)
    return spawn.get("uv") if spawn else None


def nearest_site(calibration: dict, map_name: str, u: float | None, v: float | None) -> str | None:
    """Name of the site anchor nearest to a UV point (or None if no anchors)."""
    if u is None or v is None:
        return None
    sites = site_anchors(calibration, map_name)
    if not sites:
        return None
    return min(sites, key=lambda s: (sites[s]["uv"][0] - u) ** 2 + (sites[s]["uv"][1] - v) ** 2)
