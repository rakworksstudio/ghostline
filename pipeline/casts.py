"""Join the ability-position supplement to reconstructed rounds and extract setup casts.

A *setup cast* is a defender-side cast of a placeable/set-up ability
(``common.SETUP_UTIL``) in the first ``common.SETUP_WINDOW_S`` seconds after
freeze time ends (``t = occurred_at - action_start``).

Position resolution follows ``val-ability-supplements/README.md``:

* ``ok``           -> ``interpolated`` position/view at the cast instant;
* ``gap_exceeded`` -> the frame with the smaller ``|offset_ms|`` (the
  interpolated sample can span into the next round when the caster died);
* ``missing_*``    -> ``interpolated`` when present (extrapolated/copied by the
  supplement), else the available frame;
* ``missing_both`` -> no position -> the cast is skipped.

Series precision is estimated from the supplement itself: the median gap
between the bracketing frames is ~200 ms (5 Hz) or ~1000 ms (1 Hz, VCT
Americas 2025).
"""
from __future__ import annotations

import statistics
from typing import Any

from . import common


def _from_frame(frame: dict | None) -> tuple[float, float, float, float, float, float] | None:
    if not frame:
        return None
    pos = frame.get("position") or {}
    view = frame.get("view") or {}
    if pos.get("x") is None or pos.get("y") is None:
        return None
    return (
        float(pos["x"]), float(pos["y"]), float(pos.get("z") or 0.0),
        float(view.get("x") or 0.0), float(view.get("y") or 0.0), float(view.get("z") or 0.0),
    )


def _from_interpolated(rec: dict) -> tuple[float, float, float, float, float, float] | None:
    interp = rec.get("interpolated") or {}
    pos = interp.get("position") or {}
    view = interp.get("view") or {}
    if pos.get("x") is None or pos.get("y") is None:
        return None
    return (
        float(pos["x"]), float(pos["y"]), float(pos.get("z") or 0.0),
        float(view.get("x") or 0.0), float(view.get("y") or 0.0), float(view.get("z") or 0.0),
    )


def resolve_cast_state(rec: dict) -> tuple[tuple[float, float, float, float, float, float], str] | None:
    """Return ``((x, y, z, view_x, view_y, view_z), source)`` for a supplement row."""
    quality = rec.get("quality") or ""
    before = rec.get("frame_before") or None
    after = rec.get("frame_after") or None

    if quality == "missing_both":
        return None

    if quality == "gap_exceeded":
        frames = [f for f in (before, after) if f and _from_frame(f)]
        if not frames:
            return None
        frame = min(frames, key=lambda f: abs(f.get("offset_ms") or 0))
        return _from_frame(frame), "frame"  # type: ignore[return-value]

    state = _from_interpolated(rec)
    if state is not None:
        return state, "interpolated"

    for frame in (before, after):
        state = _from_frame(frame)
        if state is not None:
            return state, "frame"
    return None


def _median_frame_gap(rec: dict) -> float | None:
    before = rec.get("frame_before") or {}
    after = rec.get("frame_after") or {}
    if before.get("offset_ms") is None or after.get("offset_ms") is None:
        return None
    return float(after["offset_ms"] - before["offset_ms"])


def classify_precision(median_gap_ms: float | None) -> str:
    if median_gap_ms is None:
        return "unknown"
    return "low-1hz" if median_gap_ms > 600 else "high-5hz"


def extract_setup_casts(series_id: str, result: dict[str, Any]) -> dict[str, Any]:
    """Join one supplement to the reconstructed rounds of ``series_id``."""
    rounds = {(r["game_id"], r["round"]): r for r in result["rounds"]}
    event_round = result.get("event_round") or {}

    gaps: list[float] = []
    candidates: list[dict[str, Any]] = []
    seen_in_grid = 0
    joined = 0

    for rec in common.iter_supplement(series_id):
        if not rec.get("in_grid"):
            continue
        seen_in_grid += 1
        gap = _median_frame_gap(rec)
        if gap is not None and len(gaps) < 500:
            gaps.append(gap)

        key = event_round.get(rec.get("grid_event_id"))
        if key is None:
            continue
        rnd = rounds.get(key)
        if rnd is None or not rnd.get("action_start_ts"):
            continue
        joined += 1

        pid = rec.get("player_id")
        player = rnd["players"].get(pid)
        if player is None:
            continue
        ability = rec.get("ability")
        if player.get("side") != "defender" or ability not in common.SETUP_UTIL:
            continue
        t = common.parse_ts(rec["occurred_at"]) - rnd["action_start_ts"]
        if not (0.0 <= t <= common.SETUP_WINDOW_S):
            continue
        resolved = resolve_cast_state(rec)
        if resolved is None:
            continue
        (x, y, z, vx, vy, vz), source = resolved
        team = rnd["teams"].get(player.get("team")) or {}
        candidates.append({
            "series_id": series_id,
            "game_id": rnd["game_id"],
            "round": rnd["round"],
            "map": rnd["map"],
            "player_id": pid,
            "name": player.get("name"),
            "character": player.get("character"),
            "team_id": player.get("team"),
            "team_name": team.get("name"),
            "ability": ability,
            "kind": common.SETUP_UTIL[ability],
            "slot": rec.get("slot"),
            "quality": rec.get("quality"),
            "position_source": source,
            "t": round(t, 3),
            "x": round(x, 1), "y": round(y, 1), "z": round(z, 1),
            "vx": round(vx, 4), "vy": round(vy, 4), "vz": round(vz, 4),
        })

    median_gap = statistics.median(gaps) if gaps else None
    precision = classify_precision(median_gap)
    for c in candidates:
        c["precision"] = precision
    candidates.sort(key=lambda c: (c["game_id"], c["round"], c["t"]))
    return {
        "casts": candidates,
        "precision": precision,
        "median_frame_gap_ms": median_gap,
        "in_grid_casts_seen": seen_in_grid,
        "in_grid_casts_joined": joined,
    }


# --------------------------------------------------------- attacker entry casts
#: Abilities that only move / heal / self-buff the attacker — excluded from the
#: clear-utility pool because they do not clear or contest a defender setup.
NON_ENTRY_ABILITIES: frozenset[str] = frozenset({
    "tailwind", "gatecrash", "high-gear", "shrouded-step", "fakeout",
    "nebula-dissipate", "refract", "ruse", "dimensional-drift", "fast-lane",
    "from-the-shadows", "light-speed", "rendezvous", "updraft", "regrowth",
    "healing-orb", "pick-me-up", "not-dead-yet", "resurrection", "saturate",
})

#: Attacker entry/clear window after freeze time (s) — slightly wider than the
#: defender setup window because clearing utility comes after the first contact.
CLEAR_WINDOW_S = 30.0


def extract_attack_casts(series_id: str, result: dict[str, Any]) -> dict[str, Any]:
    """Join one supplement to the reconstructed rounds of ``series_id`` and keep
    attacker-side entry/clear utility casts (all abilities except movement/self
    buffs) in ``0 <= t <= CLEAR_WINDOW_S`` after action start."""
    rounds = {(r["game_id"], r["round"]): r for r in result["rounds"]}
    event_round = result.get("event_round") or {}

    gaps: list[float] = []
    candidates: list[dict[str, Any]] = []

    for rec in common.iter_supplement(series_id):
        if not rec.get("in_grid"):
            continue
        gap = _median_frame_gap(rec)
        if gap is not None and len(gaps) < 500:
            gaps.append(gap)
        key = event_round.get(rec.get("grid_event_id"))
        if key is None:
            continue
        rnd = rounds.get(key)
        if rnd is None or not rnd.get("action_start_ts"):
            continue
        pid = rec.get("player_id")
        player = rnd["players"].get(pid)
        if player is None or player.get("side") != "attacker":
            continue
        ability = rec.get("ability")
        if not ability or ability in NON_ENTRY_ABILITIES:
            continue
        t = common.parse_ts(rec["occurred_at"]) - rnd["action_start_ts"]
        if not (0.0 <= t <= CLEAR_WINDOW_S):
            continue
        resolved = resolve_cast_state(rec)
        if resolved is None:
            continue
        (x, y, z, vx, vy, vz), source = resolved
        team = rnd["teams"].get(player.get("team")) or {}
        candidates.append({
            "series_id": series_id,
            "game_id": rnd["game_id"],
            "round": rnd["round"],
            "map": rnd["map"],
            "player_id": pid,
            "name": player.get("name"),
            "character": player.get("character"),
            "team_id": player.get("team"),
            "team_name": team.get("name"),
            "ability": ability,
            "slot": rec.get("slot"),
            "quality": rec.get("quality"),
            "position_source": source,
            "t": round(t, 3),
            "x": round(x, 1), "y": round(y, 1), "z": round(z, 1),
        })

    median_gap = statistics.median(gaps) if gaps else None
    precision = classify_precision(median_gap)
    for c in candidates:
        c["precision"] = precision
    candidates.sort(key=lambda c: (c["game_id"], c["round"], c["t"], str(c["player_id"])))
    return {
        "casts": candidates,
        "precision": precision,
        "median_frame_gap_ms": median_gap,
    }
