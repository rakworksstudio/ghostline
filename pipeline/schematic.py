"""Data-derived schematic map footprints for the GHOSTLINE web app.

Riot's minimap artwork is copyrighted and the GRID licence forbids committing it,
so the web app draws its own **schematic map contours** derived from where rounds
actually happen.  For every map we project all observed positions to minimap UV
(using ``.derive/calibration.json``):

* 17,271 defensive setup casts (``setup_casts.jsonl.gz``)
* 59,901 attacker entry casts (``attack_casts.jsonl.gz``)
* 6,248 bomb plants and 91,440 round-start player positions (``rounds.jsonl.gz``)

and turn that point cloud into a smooth occupancy footprint:

1. occupancy grid (128 x 128) — a cell is 1 if any observation lands in it;
2. 2-cell dilation to bridge sampling holes;
3. Gaussian smoothing (sigma = 0.9 % of the map) at 192 x 192;
4. threshold at 16 % of the peak; drop islands smaller than 18 cells and fill
   interior holes smaller than 36 cells;
5. marching-squares iso-contour + Douglas-Peucker simplification (eps = 0.35 %).

The output is a small JSON document of closed UV polygons per map plus the
calibrated site / spawn anchors.  It is an *aggregate geometry* (allowed in
``web/public/packs/`` by :func:`pipeline.emit.validate_aggregate`) and is
honestly labelled in the UI as a data-derived footprint, not Riot wall geometry.

Usage::

    python -m pipeline.schematic --out web/public/packs/maps_geometry.json
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

import numpy as np

from . import common, dataset, emit

GRID_N = 192          # contour rasterisation resolution
OCC_N = 128           # occupancy grid resolution
DILATE_CELLS = 2      # bridge small sampling gaps
SMOOTH_SIGMA = 2.2    # px at GRID_N (roughly 1.1 % of the map)
THRESHOLD_FRAC = 0.16 # fraction of the smoothed peak
MIN_ISLAND_CELLS = 18 # ~0.5 % of the map
MAX_HOLE_CELLS = 36
SIMPLIFY_EPS = 0.0035 # Douglas-Peucker tolerance in UV
MIN_LOOP_LEN = 0.03   # drop tiny contour specks


def _to_uv(map_cal: dict, x: float, y: float) -> tuple[float, float]:
    uv = map_cal["uv"]
    return (y * uv["x_multiplier"] + uv["x_scalar_to_add"],
            x * uv["y_multiplier"] + uv["y_scalar_to_add"])


def collect_points(derive_dir: Path, calibration: dict) -> tuple[dict[str, list[tuple[float, float]]], dict[str, dict]]:
    """Stream the derived artifacts and return UV points + per-map source counts."""
    maps = calibration.get("maps") or {}
    pts: dict[str, list[tuple[float, float]]] = defaultdict(list)
    counts: dict[str, dict[str, int]] = defaultdict(lambda: {"setup_casts": 0, "attack_casts": 0,
                                                               "plants": 0, "round_start": 0})

    def add(map_name: str, kind: str, x, y):
        mcal = maps.get(map_name)
        if not mcal or x is None or y is None:
            return
        u, v = _to_uv(mcal, float(x), float(y))
        if 0.0 <= u <= 1.0 and 0.0 <= v <= 1.0:
            pts[map_name].append((u, v))
            counts[map_name][kind] += 1

    with gzip.open(derive_dir / "setup_casts.jsonl.gz", "rt", encoding="utf-8") as stream:
        for line in stream:
            c = json.loads(line)
            add(c["map"], "setup_casts", c.get("x"), c.get("y"))
    with gzip.open(derive_dir / "attack_casts.jsonl.gz", "rt", encoding="utf-8") as stream:
        for line in stream:
            c = json.loads(line)
            add(c["map"], "attack_casts", c.get("x"), c.get("y"))
    with gzip.open(derive_dir / "rounds.jsonl.gz", "rt", encoding="utf-8") as stream:
        for line in stream:
            r = json.loads(line)
            plant = r.get("plant") or {}
            if plant:
                add(r["map"], "plants", plant.get("x"), plant.get("y"))
            for p in (r.get("players") or {}).values():
                add(r["map"], "round_start", p.get("x"), p.get("y"))
    return pts, counts


# --------------------------------------------------------------------- raster
def _blur(a: np.ndarray, sigma: float) -> np.ndarray:
    r = max(1, int(math.ceil(sigma * 3)))
    x = np.arange(-r, r + 1)
    k = np.exp(-(x * x) / (2.0 * sigma * sigma))
    k /= k.sum()
    pad = np.pad(a, r, mode="edge")
    tmp = np.zeros_like(a)
    for i, w in enumerate(k):
        tmp += w * pad[i:i + a.shape[0], r:r + a.shape[1]]
    pad = np.pad(tmp, r, mode="edge")
    out = np.zeros_like(a)
    for i, w in enumerate(k):
        out += w * pad[r:r + a.shape[0], i:i + a.shape[1]]
    return out


def _label(mask: np.ndarray) -> tuple[np.ndarray, dict[int, list[tuple[int, int]]]]:
    """4-connected component labelling (small grids, pure Python BFS)."""
    h, w = mask.shape
    lab = np.zeros((h, w), dtype=np.int32)
    comps: dict[int, list[tuple[int, int]]] = {}
    cur = 0
    ys, xs = np.nonzero(mask)
    open_mask = mask.copy()
    for y, x in zip(ys.tolist(), xs.tolist()):
        if not open_mask[y, x]:
            continue
        cur += 1
        stack = [(y, x)]
        open_mask[y, x] = False
        cells: list[tuple[int, int]] = []
        while stack:
            cy, cx = stack.pop()
            cells.append((cy, cx))
            lab[cy, cx] = cur
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = cy + dy, cx + dx
                if 0 <= ny < h and 0 <= nx < w and open_mask[ny, nx]:
                    open_mask[ny, nx] = False
                    stack.append((ny, nx))
        comps[cur] = cells
    return lab, comps


def _marching_squares(g: np.ndarray, level: float) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    segs: list[tuple[tuple[float, float], tuple[float, float]]] = []
    h, w = g.shape

    def interp(p1, p2, v1, v2):
        t = (level - v1) / (v2 - v1) if v2 != v1 else 0.5
        return (p1[0] + t * (p2[0] - p1[0]), p1[1] + t * (p2[1] - p1[1]))

    table = {
        1: ((3, 0),), 2: ((0, 1),), 3: ((3, 1),), 4: ((1, 2),),
        5: ((3, 0), (1, 2)), 6: ((0, 2),), 7: ((3, 2),), 8: ((3, 2),),
        9: ((0, 2),), 10: ((0, 1), (3, 2)), 11: ((1, 2),), 12: ((3, 1),),
        13: ((0, 1),), 14: ((3, 0),),
    }
    for y in range(h - 1):
        row0, row1 = g[y], g[y + 1]
        for x in range(w - 1):
            v00 = float(row0[x]); v10 = float(row0[x + 1])
            v11 = float(row1[x + 1]); v01 = float(row1[x])
            idx = ((1 if v00 > level else 0) | (2 if v10 > level else 0) |
                   (4 if v11 > level else 0) | (8 if v01 > level else 0))
            if idx in (0, 15):
                continue
            pts = (
                interp(((x + 0.5) / w, (y + 0.5) / h), ((x + 1.5) / w, (y + 0.5) / h), v00, v10),   # 0 top
                interp(((x + 1.5) / w, (y + 0.5) / h), ((x + 1.5) / w, (y + 1.5) / h), v10, v11),   # 1 right
                interp(((x + 0.5) / w, (y + 1.5) / h), ((x + 1.5) / w, (y + 1.5) / h), v01, v11),   # 2 bottom
                interp(((x + 0.5) / w, (y + 0.5) / h), ((x + 0.5) / w, (y + 1.5) / h), v00, v01),   # 3 left
            )
            for a, b in table[idx]:
                segs.append((pts[a], pts[b]))
    return segs


def _link_loops(segs) -> list[list[tuple[float, float]]]:
    def key(p):
        return (round(p[0], 5), round(p[1], 5))

    adj: dict[tuple[float, float], list[tuple[int, tuple[float, float]]]] = defaultdict(list)
    for i, (a, b) in enumerate(segs):
        adj[key(a)].append((i, b))
        adj[key(b)].append((i, a))
    used = [False] * len(segs)
    loops = []
    for i, (a, b) in enumerate(segs):
        if used[i]:
            continue
        used[i] = True
        chain = [a, b]
        cur = key(b)
        start = key(a)
        for _ in range(len(segs) + 2):
            if cur == start:
                break
            nxt = None
            for j, p in adj[cur]:
                if not used[j]:
                    nxt = (j, p)
                    break
            if nxt is None:
                break
            j, p = nxt
            used[j] = True
            chain.append(p)
            cur = key(p)
        if len(chain) > 3:
            loops.append(chain)
    return loops


def _rdp(points: list[tuple[float, float]], eps: float) -> list[tuple[float, float]]:
    if len(points) < 3:
        return points
    a, b = points[0], points[-1]
    dx, dy = b[0] - a[0], b[1] - a[1]
    denom = dx * dx + dy * dy
    dmax = 0.0
    idx = 0
    for i in range(1, len(points) - 1):
        p = points[i]
        if denom == 0.0:
            d = math.hypot(p[0] - a[0], p[1] - a[1])
        else:
            t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / denom))
            d = math.hypot(p[0] - (a[0] + t * dx), p[1] - (a[1] + t * dy))
        if d > dmax:
            dmax, idx = d, i
    if dmax > eps:
        left = _rdp(points[:idx + 1], eps)
        right = _rdp(points[idx:], eps)
        return left[:-1] + right
    return [a, b]


def footprint(points: Iterable[tuple[float, float]], *, grid_n: int = GRID_N,
              occ_n: int = OCC_N, dilate: int = DILATE_CELLS,
              sigma: float = SMOOTH_SIGMA, threshold_frac: float = THRESHOLD_FRAC,
              min_island: int = MIN_ISLAND_CELLS, max_hole: int = MAX_HOLE_CELLS,
              eps: float = SIMPLIFY_EPS) -> list[list[list[float]]]:
    """Turn a UV point cloud into simplified closed contour loops (UV 0..1)."""
    occ = np.zeros((occ_n, occ_n), dtype=np.float32)
    for u, v in points:
        x = min(occ_n - 1, max(0, int(u * occ_n)))
        y = min(occ_n - 1, max(0, int(v * occ_n)))
        occ[y, x] = 1.0
    if not occ.any():
        return []
    if dilate > 0:
        pad = np.pad(occ, dilate)
        grown = np.zeros_like(occ)
        for dy in range(-dilate, dilate + 1):
            for dx in range(-dilate, dilate + 1):
                grown = np.maximum(grown, pad[dilate + dy:dilate + dy + occ_n,
                                             dilate + dx:dilate + dx + occ_n])
        occ = grown
    idx = np.arange(grid_n) * occ_n // grid_n
    grid = occ[np.ix_(idx, idx)]
    smooth = _blur(grid, sigma)
    level = threshold_frac * float(smooth.max())
    mask = smooth > level

    lab, comps = _label(mask)
    cleaned = np.zeros_like(mask)
    for cells in comps.values():
        if len(cells) >= min_island:
            for y, x in cells:
                cleaned[y, x] = True
    # fill small interior holes
    _, inv_comps = _label(~cleaned)
    for cells in inv_comps.values():
        touches = any(y == 0 or y == grid_n - 1 or x == 0 or x == grid_n - 1 for y, x in cells)
        if not touches and len(cells) <= max_hole:
            for y, x in cells:
                cleaned[y, x] = True
    soft = _blur(cleaned.astype(np.float32), 1.2)
    # Pad with a zero border so contours that touch the map edge close inside the
    # extended grid instead of jumping across the map when linked.
    padded = np.pad(soft, 1, mode="constant", constant_values=0.0)
    extend = grid_n + 2
    loops = _link_loops(_marching_squares(padded, 0.5))
    out: list[list[list[float]]] = []
    for lp in loops:
        # padded pixel coordinate -> original UV coordinate
        lp = [((p[0] * extend - 1.0) / grid_n, (p[1] * extend - 1.0) / grid_n) for p in lp]
        length = sum(math.dist(lp[i], lp[i + 1]) for i in range(len(lp) - 1))
        if length < MIN_LOOP_LEN:
            continue
        simp = _rdp(lp, eps)
        if len(simp) < 3:
            continue
        out.append([[round(max(-0.01, min(1.01, p[0])), 4), round(max(-0.01, min(1.01, p[1])), 4)] for p in simp])
    out.sort(key=lambda loop: -abs(sum(loop[i][0] * loop[(i + 1) % len(loop)][1] -
                                        loop[(i + 1) % len(loop)][0] * loop[i][1]
                                        for i in range(len(loop)))))
    return out


def build_geometry(derive_dir: Path | None = None, calibration: dict | None = None,
                   maps: list[str] | None = None) -> dict[str, Any]:
    derive_dir = Path(derive_dir) if derive_dir is not None else common.derive_dir()
    calibration = calibration if calibration is not None else dataset.load_calibration(derive_dir)
    pts, counts = collect_points(derive_dir, calibration)
    cal_maps = calibration.get("maps") or {}
    wanted = [m for m in sorted(cal_maps) if maps is None or m in maps]
    out_maps: dict[str, Any] = {}
    for name in wanted:
        mcal = cal_maps[name]
        loops = footprint(pts.get(name, []))
        anchors = mcal.get("anchors") or {}
        out_maps[name] = {
            "display_name": mcal.get("display_name") or name.title(),
            "footprint": loops,
            "sites": {s: [round(v["uv"][0], 4), round(v["uv"][1], 4)]
                      for s, v in sorted((anchors.get("sites") or {}).items()) if v.get("uv")},
            "spawns": {s: [round(v["uv"][0], 4), round(v["uv"][1], 4)]
                       for s, v in sorted((anchors.get("spawns") or {}).items()) if v.get("uv")},
            "counts": counts.get(name, {}),
        }
    return {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "grid_n": GRID_N,
        "method": {
            "source": "all defensive setup casts + attacker entry casts + bomb plants + "
                      "round-start player positions, projected to minimap UV with calibration.json",
            "footprint": "occupancy 128x128 -> 2-cell dilation -> Gaussian smoothing -> "
                         "threshold 16% of peak -> small-island / hole cleanup -> marching squares "
                         "-> Douglas-Peucker (0.35% of map)",
            "notice": "Schematic footprint derived from where utility, plants and players "
                      "actually occur. It is not Riot wall geometry.",
        },
        "maps": out_maps,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Build data-derived schematic map footprints")
    ap.add_argument("--out", default=str(common.REPO_ROOT / "web" / "public" / "packs" / "maps_geometry.json"))
    ap.add_argument("--derive", default=None)
    args = ap.parse_args(argv)
    t0 = time.time()
    geo = build_geometry(args.derive)
    written = emit.write_pack(args.out, geo)
    print(json.dumps({
        "out": args.out, "maps": len(geo["maps"]), "bytes": written,
        "loops": {m: len(v["footprint"]) for m, v in geo["maps"].items()},
        "seconds": round(time.time() - t0, 1),
    }, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
