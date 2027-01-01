"""Shared constants, paths and streaming helpers for the GHOSTLINE pipeline.

GRID data is read-only from ``STL_DATA_DIR`` (a clone kept OUTSIDE this repo).
Derived artifacts go to ``GHOSTLINE_DERIVE_DIR`` (default ``<repo>/.derive``,
git-ignored). Nothing in this module writes raw data into the repository.
"""
from __future__ import annotations

import csv
import json
import os
import pathlib
from datetime import datetime, timezone
from typing import Any, Iterator

import zstandard as zstd

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
DEFAULT_DATA_DIR = REPO_ROOT.parent / "stl-hackathon-2026-grid-starter"

#: Placeable / pre-round setup utility we reconstruct (GRID ability ids).
#: ``placed`` = sits where the caster stands / right in front;
#: ``thrown`` = travels, so the cast origin is only the launch point.
SETUP_UTIL: dict[str, str] = {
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

#: Setup window: seconds after freeze time ends (action start).
SETUP_WINDOW_S = 25.0

#: Pool definition (PLAN.md 4.1): VCT Americas 2025 + Game Changers NA 2026.
POOL_EVENTS: tuple[str, ...] = (
    "VCT Americas - Kickoff 2025",
    "VCT Americas - Stage 1 2025",
    "VCT Americas - Stage 2 2025",
    "Game Changers NA - Kickoff 2026",
    "Game Changers NA - Split 1 2026",
    "Game Changers NA - Split 2 2026",
)


def data_dir() -> pathlib.Path:
    """Root of the GRID starter clone (never inside this repo)."""
    return pathlib.Path(os.environ.get("STL_DATA_DIR", str(DEFAULT_DATA_DIR)))


def derive_dir() -> pathlib.Path:
    """Git-ignored working directory for derived artifacts."""
    return pathlib.Path(os.environ.get("GHOSTLINE_DERIVE_DIR", str(REPO_ROOT / ".derive")))


def parse_ts(value: str) -> float:
    """UTC ISO-8601 timestamp -> epoch seconds (float)."""
    return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()


def iso_utc(ts: float) -> str:
    """Epoch seconds -> UTC ISO-8601 with millisecond precision."""
    dt = datetime.fromtimestamp(ts, tz=timezone.utc)
    return dt.strftime("%Y-%m-%dT%H:%M:%S.") + f"{dt.microsecond // 1000:03d}Z"


def active_game(series_state: dict) -> dict:
    """A full series state lists every game played so far; the live game is the last."""
    return series_state["games"][-1]


def feed_path(series_id: str) -> pathlib.Path:
    return data_dir() / "val" / f"events_{series_id}_grid.jsonl.zst"


def supplement_path(series_id: str) -> pathlib.Path:
    return data_dir() / "val-ability-supplements" / f"{series_id}.jsonl.zst"


def iter_envelopes(series_id: str) -> Iterator[dict[str, Any]]:
    """Stream one feed file line by line (never loads a whole feed into memory)."""
    with zstd.open(feed_path(series_id), "rt", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)


def iter_supplement(series_id: str) -> Iterator[dict[str, Any]]:
    """Stream one ability-position supplement file (one cast per line)."""
    with zstd.open(supplement_path(series_id), "rt", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)


def read_meta_csv(name: str) -> list[dict[str, str]]:
    with open(data_dir() / "meta" / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def read_series_csv() -> list[dict[str, str]]:
    with open(data_dir() / "val" / "series.csv", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))
