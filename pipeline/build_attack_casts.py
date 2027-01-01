"""Build the optional ``.derive/attack_casts.jsonl.gz`` artifact (Day 5 support).

For the Clear Spots engine we need to know *where attackers stood when they
played entry / clear utility* against a defender setup.  The GRID supplement
already contains every ability cast with its 3D position, so this batch runner
streams the same pool of series as Day 1 and keeps attacker-side casts of
non-movement abilities in the first 30 s after freeze time.  Output is
git-ignored under ``.derive/``; only aggregates built from it reach the packs.

Usage::

    python -m pipeline.build_attack_casts --workers 4
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor

from . import casts, common, dataset, ingest, rounds


def process_series(series_id: str) -> dict:
    t0 = time.time()
    res = rounds.reconstruct_series(series_id)
    ext = casts.extract_attack_casts(series_id, res)
    return {"series_id": series_id, "casts": ext["casts"], "precision": ext["precision"],
            "seconds": round(time.time() - t0, 2)}


def build(workers: int | None = None, derive=None) -> dict:
    derive = derive or common.derive_dir()
    derive.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    index = dataset.load_index(derive)
    series_ids = ingest.valid_series_ids(index)
    workers = workers or min(8, os.cpu_count() or 1)
    rows: list[dict] = []
    if workers <= 1:
        results = [process_series(sid) for sid in series_ids]
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            results = list(pool.map(process_series, series_ids, chunksize=2))
    for res in results:
        rows.extend(res["casts"])
    rows.sort(key=lambda c: (c["series_id"], c["game_id"], c["round"], c["t"]))
    out = derive / "attack_casts.jsonl.gz"
    with gzip.open(out, "wt", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
    summary = {
        "series": len(results), "attack_casts": len(rows),
        "rounds_with_attack_casts": len({dataset.round_key(r) for r in rows}),
        "abilities": len({r["ability"] for r in rows}),
        "window_s": casts.CLEAR_WINDOW_S,
        "wall_seconds": round(time.time() - t0, 1),
    }
    (derive / "attack_casts_summary.json").write_text(json.dumps(summary, indent=1))
    return summary


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--workers", type=int, default=None)
    args = ap.parse_args(argv)
    print(json.dumps(build(workers=args.workers), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
