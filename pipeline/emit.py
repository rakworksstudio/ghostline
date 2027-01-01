"""Aggregate-pack guard for everything written under ``web/public/packs/``.

The GRID licence allows aggregate results in the repository but no raw data or
derived per-cast extracts.  This module is the last line of defence: before a
pack file is written, :func:`validate_aggregate` walks the object and refuses

* raw feed / supplement keys (``grid_event_id``, ``occurred_at``,
  ``frame_before``, ``frame_after``, ``interpolated``, ``seriesState``, ...);
* anything shaped like a per-cast row (a dict with ``ability`` **and** ``t`` or
  ``player_id``);
* round-evidence lists that carry anything other than the allowed round
  reference keys (identifiers and aggregate flags, no positions);
* rasters or lists longer than :data:`MAX_LIST_LEN` (guards against accidental
  raw dumps).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

#: Keys that only exist on raw GRID feed/supplement rows.
RAW_KEYS = frozenset({
    "grid_event_id", "occurred_at", "frame_before", "frame_after", "interpolated",
    "seriesState", "seriesStateDelta", "includesFullState",
    "vx", "vy", "vz", "position_source", "slot",
})

#: Allowed keys of a round reference inside an evidence list.
ROUND_REF_KEYS = frozenset({
    "series_id", "game_id", "game_number", "round", "date", "event", "patch",
    "precision", "defender_won", "plant_site", "similarity",
})

#: Keys whose list values must be round references only.
ROUND_REF_LISTS = frozenset({"rounds", "evidence_rounds"})

#: A single JSON array longer than this is almost certainly a raw dump (rasters
#: are 32x32 = 1024; the biggest legitimate block is 4096).
MAX_LIST_LEN = 4096


def find_violations(obj: Any, path: str = "$") -> list[str]:
    """Return a list of human-readable violations (empty when clean)."""
    problems: list[str] = []
    if isinstance(obj, dict):
        for key in obj:
            if key in RAW_KEYS:
                problems.append(f"{path}.{key}: raw GRID field is not allowed in packs")
        if "ability" in obj and ("t" in obj or "player_id" in obj):
            problems.append(f"{path}: per-cast row shape (ability + t/player_id) is not allowed")
        for key, value in obj.items():
            child = f"{path}.{key}"
            if key in ROUND_REF_LISTS and isinstance(value, list):
                for idx, row in enumerate(value):
                    if not isinstance(row, dict):
                        problems.append(f"{child}[{idx}]: round reference must be an object")
                        continue
                    extra = set(row) - ROUND_REF_KEYS
                    if extra:
                        problems.append(f"{child}[{idx}]: unexpected round-ref keys {sorted(extra)}")
            problems.extend(find_violations(value, child))
    elif isinstance(obj, list):
        if len(obj) > MAX_LIST_LEN:
            problems.append(f"{path}: list length {len(obj)} exceeds {MAX_LIST_LEN}")
        for idx, value in enumerate(obj):
            problems.extend(find_violations(value, f"{path}[{idx}]"))
    elif isinstance(obj, float):
        if obj != obj or obj in (float("inf"), float("-inf")):
            problems.append(f"{path}: non-finite float")
    return problems


def validate_aggregate(obj: Any) -> None:
    """Raise ``ValueError`` if ``obj`` is not a safe aggregate pack."""
    problems = find_violations(obj)
    if problems:
        raise ValueError("aggregate pack guard failed:\n  " + "\n  ".join(problems[:20]))


def write_pack(path: str | Path, obj: Any) -> int:
    """Validate then write compact JSON to ``path``; returns bytes written."""
    validate_aggregate(obj)
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    target.write_text(text, encoding="utf-8")
    return len(text.encode("utf-8"))


# --------------------------------------------------------------------------- #
# Ghost Round demo excerpts (web/public/packs/ghost/<team>/<map>.json)
#
# The starter-repo licence (§4(b)) allows *small excerpts reasonably necessary
# to demonstrate the Project*.  The Ghost Round viewer needs a handful of example
# rounds; everything else in packs/ stays aggregate-only.  The guard below keeps
# that excerpt strictly bounded (no raw keys, max 3 setups x 3 rounds, 10
# standing rows, 24 cast rows) and is the only writer allowed to emit per-round
# positions.
# --------------------------------------------------------------------------- #
GHOST_MAX_SETUPS = 3
GHOST_MAX_ROUNDS_PER_SETUP = 3
GHOST_MAX_STANDING = 10
GHOST_MAX_CASTS = 24
GHOST_NOTICE_HINT = "excerpt"


def find_ghost_violations(obj: Any) -> list[str]:
    problems: list[str] = []
    if not isinstance(obj, dict):
        return ["$: ghost excerpt must be an object"]
    if obj.get("v") != 1:
        problems.append("$.v: ghost excerpt schema version must be 1")
    notice = obj.get("notice")
    if not isinstance(notice, str) or GHOST_NOTICE_HINT not in notice.lower():
        problems.append("$.notice: must carry the demo-excerpt notice")
    # raw GRID keys / non-finite floats anywhere (same rules as aggregates, but
    # the round-reference-list rule does not apply to ghost round objects)
    problems.extend(_scan_raw_keys(obj))
    setups = obj.get("setups")
    if not isinstance(setups, list) or len(setups) > GHOST_MAX_SETUPS:
        problems.append("$.setups: at most %d setups allowed" % GHOST_MAX_SETUPS)
        return problems
    for si, setup in enumerate(setups):
        sp = f"$.setups[{si}]"
        rounds = setup.get("rounds") if isinstance(setup, dict) else None
        if not isinstance(rounds, list) or len(rounds) > GHOST_MAX_ROUNDS_PER_SETUP:
            problems.append(f"{sp}.rounds: at most {GHOST_MAX_ROUNDS_PER_SETUP} rounds allowed")
            continue
        for ri, rnd in enumerate(rounds):
            rp = f"{sp}.rounds[{ri}]"
            if not isinstance(rnd, dict):
                problems.append(f"{rp}: round must be an object")
                continue
            standing = rnd.get("standing") or []
            if len(standing) > GHOST_MAX_STANDING:
                problems.append(f"{rp}.standing: more than {GHOST_MAX_STANDING} rows")
            for row in standing:
                if not isinstance(row, list) or len(row) != 5 or row[0] not in ("d", "a"):
                    problems.append(f"{rp}.standing: row must be [side,agent,player,u,v]")
                    break
            casts = rnd.get("casts") or []
            if len(casts) > GHOST_MAX_CASTS:
                problems.append(f"{rp}.casts: more than {GHOST_MAX_CASTS} rows")
            for row in casts:
                if not isinstance(row, list) or len(row) != 11:
                    problems.append(f"{rp}.casts: row must be an 11-tuple")
                    break
            plant = rnd.get("plant")
            if plant is not None and (not isinstance(plant, list) or len(plant) != 3):
                problems.append(f"{rp}.plant: must be [u,v,site] or null")
    return problems


def _scan_raw_keys(value: Any, path: str = "$") -> list[str]:
    problems: list[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            if key in RAW_KEYS:
                problems.append(f"{path}.{key}: raw GRID field is not allowed in a ghost excerpt")
        if "ability" in value and ("t" in value or "player_id" in value):
            problems.append(f"{path}: per-cast dict shape (ability + t/player_id) is not allowed")
        for key, child in value.items():
            problems.extend(_scan_raw_keys(child, f"{path}.{key}"))
    elif isinstance(value, list):
        for idx, child in enumerate(value):
            problems.extend(_scan_raw_keys(child, f"{path}[{idx}]"))
    elif isinstance(value, float) and (value != value or value in (float("inf"), float("-inf"))):
        problems.append(f"{path}: non-finite float")
    return problems


def validate_ghost_excerpt(obj: Any) -> None:
    """Raise ``ValueError`` when a Ghost Round excerpt breaks its bounds."""
    problems = find_ghost_violations(obj)
    if problems:
        raise ValueError("ghost excerpt guard failed:\n  " + "\n  ".join(problems[:20]))


def write_ghost_excerpt(path: str | Path, obj: Any) -> int:
    """Validate then write a bounded Ghost Round excerpt; returns bytes written."""
    validate_ghost_excerpt(obj)
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    target.write_text(text, encoding="utf-8")
    return len(text.encode("utf-8"))
