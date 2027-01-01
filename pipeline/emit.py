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
