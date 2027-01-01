"""Day-1 batch runner: reconstruct every pool series and write ``.derive/`` artifacts.

Usage (from the repo root, GRID data cloned next to it):

    STL_DATA_DIR=../stl-hackathon-2026-grid-starter python -m pipeline.build_derive
    python -m pipeline.build_derive --workers 8 --limit 4      # quick check

Outputs (all git-ignored, under ``.derive/``):

* ``index.json``          pool definition + meta summary (``ingest``)
* ``rounds.jsonl.gz``     one reconstructed round per line
* ``setup_casts.jsonl.gz`` defender setup casts, ``0 <= t <= 25 s`` after action start
* ``series_stats.json``   per-series counters (no event rows)
* ``verify_report.json``  comparison against ``meta/games.csv`` (rounds, winners, maps)
* ``summary.json``        aggregate counters for the pack builder / docs
"""
from __future__ import annotations

import argparse
import collections
import gzip
import json
import os
import statistics
import time
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from typing import Any

from . import casts, common, ingest, rounds, verify


def process_series(series_id: str) -> dict[str, Any]:
    """Worker: one streaming feed pass + one supplement pass -> rounds + setup casts."""
    t0 = time.time()
    res = rounds.reconstruct_series(series_id)
    ext = casts.extract_setup_casts(series_id, res)
    return {
        "series_id": series_id,
        "games": res["games"],
        "rounds": res["rounds"],
        "void_rounds": len(res.get("void_rounds") or []),
        "counts": res["counts"],
        "casts": ext["casts"],
        "precision": ext["precision"],
        "median_frame_gap_ms": ext["median_frame_gap_ms"],
        "in_grid_casts_seen": ext["in_grid_casts_seen"],
        "in_grid_casts_joined": ext["in_grid_casts_joined"],
        "seconds": round(time.time() - t0, 2),
    }


def _write_jsonl_gz(path, rows: list[dict[str, Any]]) -> None:
    with gzip.open(path, "wt", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")))
            f.write("\n")


def _summarise(series_stats: list[dict[str, Any]], all_rounds: list[dict[str, Any]],
               all_casts: list[dict[str, Any]], issues: list[dict[str, Any]]) -> dict[str, Any]:
    maps: dict[str, dict[str, int]] = collections.defaultdict(lambda: {"rounds": 0, "setup_casts": 0})
    abilities: collections.Counter[str] = collections.Counter()
    kinds: collections.Counter[str] = collections.Counter()
    quality: collections.Counter[str] = collections.Counter()
    precision: collections.Counter[str] = collections.Counter()
    side_rounds = collections.Counter()
    team_casts = collections.Counter()

    for r in all_rounds:
        maps[r["map"]]["rounds"] += 1
        if r.get("winner_side"):
            side_rounds[r["winner_side"]] += 1
    for c in all_casts:
        maps[c["map"]]["setup_casts"] += 1
        abilities[c["ability"]] += 1
        kinds[c["kind"]] += 1
        quality[c.get("quality") or "?"] += 1
        precision[c.get("precision") or "?"] += 1
        team_casts[c["team_name"]] += 1

    ts = [c["t"] for c in all_casts]
    rounds_with_casts = {(c["series_id"], c["game_id"], c["round"]) for c in all_casts}
    return {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "series_processed": len(series_stats),
        "games": sum(s["games"] for s in series_stats),
        "rounds": len(all_rounds),
        "rounds_with_action_start": sum(1 for r in all_rounds if r.get("action_start_ts")),
        "rounds_with_winner": sum(1 for r in all_rounds if r.get("winner_team_id")),
        "rounds_with_plant": sum(1 for r in all_rounds if r.get("plant")),
        "void_rounds": sum(s.get("void_rounds", 0) for s in series_stats),
        "rounds_with_setup_casts": len(rounds_with_casts),
        "setup_casts": len(all_casts),
        "setup_casts_by_kind": dict(kinds),
        "setup_casts_by_quality": dict(quality),
        "setup_casts_by_precision": dict(precision),
        "setup_casts_by_ability": dict(abilities.most_common()),
        "setup_cast_time_s": {
            "median": round(statistics.median(ts), 2) if ts else None,
            "p90": round(sorted(ts)[int(len(ts) * 0.9)], 2) if ts else None,
            "max": round(max(ts), 2) if ts else None,
        },
        "maps": dict(maps),
        "round_winners_by_side": dict(side_rounds),
        "validation": {
            "series_checked": len(series_stats),
            "issues_total": len(issues),
            "issue_counts": dict(collections.Counter(i["kind"] for i in issues)),
        },
        "wall_seconds": round(sum(s["seconds"] for s in series_stats) / max(1, os.cpu_count() or 1), 1),
    }


def build(workers: int | None = None, limit: int | None = None, derive=None) -> dict[str, Any]:
    derive = derive or common.derive_dir()
    derive.mkdir(parents=True, exist_ok=True)
    t0 = time.time()

    index = ingest.build_index(derive)
    series_ids = ingest.valid_series_ids(index)
    meta_games = ingest.meta_games_for(index)
    if limit:
        series_ids = series_ids[:limit]

    workers = workers or min(8, os.cpu_count() or 1)
    results: list[dict[str, Any]] = []
    if workers <= 1 or len(series_ids) <= 1:
        results = [process_series(sid) for sid in series_ids]
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            for res in pool.map(process_series, series_ids, chunksize=2):
                results.append(res)

    all_rounds: list[dict[str, Any]] = []
    all_casts: list[dict[str, Any]] = []
    series_stats: list[dict[str, Any]] = []
    issues: list[dict[str, Any]] = []

    for res in results:
        sid = res["series_id"]
        all_rounds.extend(res["rounds"])
        all_casts.extend(res["casts"])
        report = verify.verify_series(meta_games.get(sid, []), res)
        issues.extend(report["issues"])
        series_stats.append({
            "series_id": sid,
            "games": len(res["games"]),
            "rounds": len(res["rounds"]),
            "void_rounds": res.get("void_rounds", 0),
            "rounds_with_action_start": sum(1 for r in res["rounds"] if r.get("action_start_ts")),
            "rounds_with_winner": sum(1 for r in res["rounds"] if r.get("winner_team_id")),
            "plants": sum(1 for r in res["rounds"] if r.get("plant")),
            "setup_casts": len(res["casts"]),
            "precision": res["precision"],
            "median_frame_gap_ms": res["median_frame_gap_ms"],
            "in_grid_casts_seen": res["in_grid_casts_seen"],
            "in_grid_casts_joined": res["in_grid_casts_joined"],
            "verify_ok": not report["issues"],
            "verify_issue_counts": report["counts"],
            "seconds": res["seconds"],
        })

    all_rounds.sort(key=lambda r: (r["series_id"], r.get("game_number") or 0, r["round"]))
    all_casts.sort(key=lambda c: (c["series_id"], c["game_id"], c["round"], c["t"]))

    _write_jsonl_gz(derive / "rounds.jsonl.gz", all_rounds)
    _write_jsonl_gz(derive / "setup_casts.jsonl.gz", all_casts)
    (derive / "series_stats.json").write_text(json.dumps(series_stats, indent=1), encoding="utf-8")
    (derive / "verify_report.json").write_text(json.dumps({
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "series_checked": len(results),
        "issues_total": len(issues),
        "issues": issues,
    }, ensure_ascii=False, indent=1), encoding="utf-8")

    summary = _summarise(series_stats, all_rounds, all_casts, issues)
    summary["pool"] = {k: index["summary"][k] for k in (
        "series_pool", "series_valid", "series_excluded_invalid", "games_valid", "rounds_expected")}
    summary["index_summary"] = index["summary"]
    summary["wall_seconds_actual"] = round(time.time() - t0, 1)
    (derive / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    return summary


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--workers", type=int, default=None)
    ap.add_argument("--limit", type=int, default=None, help="only process the first N valid series (debug)")
    args = ap.parse_args(argv)

    summary = build(workers=args.workers, limit=args.limit)
    echo = {k: summary[k] for k in (
        "series_processed", "games", "rounds", "rounds_with_action_start", "rounds_with_winner",
        "rounds_with_plant", "rounds_with_setup_casts", "setup_casts", "setup_casts_by_kind",
        "setup_casts_by_quality", "setup_casts_by_precision", "setup_cast_time_s",
        "round_winners_by_side", "validation", "wall_seconds_actual")}
    print(json.dumps(echo, ensure_ascii=False, indent=1))
    print("maps:", json.dumps(summary["maps"]))
    print("top abilities:", json.dumps(dict(list(summary["setup_casts_by_ability"].items())[:12])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
