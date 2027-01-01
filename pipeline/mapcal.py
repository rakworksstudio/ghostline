"""Day-2 map calibration: GRID world coordinates (cm) -> minimap UV in [0, 1].

The public valorant-api map metadata gives a linear world -> minimap transform
per map. **The world axes are swapped relative to the image axes**:

    u = world_y * xMultiplier + xScalarToAdd
    v = world_x * yMultiplier + yScalarToAdd

Applying the multipliers to (x, y) in the same order (no swap) pushes players
off the minimap for 9 of the 13 pool maps (see ``candidates.api_xy`` below).

The transform is *checked against GRID-derived anchors*:

* spawn centroids — mean freeze-time position of the defenders / attackers,
* site clusters — k-means (k = number of API site callouts) over bomb plants,

matched to the API callouts of the same name. A least-squares affine fit from
GRID world to UV (6 parameters) is evaluated as an alternative candidate. The
swapped API transform is preferred: with it every pool position, plant and
setup cast lands inside the minimap and the anchor residuals stay within
callout precision. Anchors whose residual exceeds ``ANCHOR_OUTLIER_CM`` are
listed (some API callout locations are off, e.g. Summit attacker spawn).

Everything here is metadata / aggregates; the API response is cached in
``.derive/valorant_maps.json`` (git-ignored) and the calibration output in
``.derive/calibration.json``.
"""
from __future__ import annotations

import collections
import json
import urllib.request
from datetime import datetime, timezone
from typing import Any

import numpy as np

from . import common

API_URL = "https://valorant-api.com/v1/maps"
ANCHOR_OUTLIER_CM = 1500.0
ACCEPT_IN_BOUNDS = 0.99


def load_api_maps(derive=None, fetch: bool = False) -> dict[str, dict[str, Any]]:
    """Load valueant-api map metadata (cached in ``.derive/valorant_maps.json``)."""
    derive = derive or common.derive_dir()
    path = derive / "valorant_maps.json"
    if fetch or not path.exists():
        req = urllib.request.Request(
            API_URL,
            headers={"User-Agent": "ghostline-map-calibration/1.0", "Accept": "application/json"},
        )
        raw = json.loads(urllib.request.urlopen(req, timeout=60).read().decode("utf-8"))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(raw), encoding="utf-8")
    else:
        raw = json.loads(path.read_text(encoding="utf-8"))

    out: dict[str, dict[str, Any]] = {}
    for m in raw.get("data", []):
        if not m.get("displayIcon") or not m.get("mapUrl"):
            continue  # training maps without a minimap
        name = (m.get("displayName") or "").lower()
        out[name] = {
            "display_name": m.get("displayName"),
            "uuid": m.get("uuid"),
            "icon_url": m.get("displayIcon"),
            "x_multiplier": m.get("xMultiplier"),
            "y_multiplier": m.get("yMultiplier"),
            "x_scalar_to_add": m.get("xScalarToAdd"),
            "y_scalar_to_add": m.get("yScalarToAdd"),
            "callouts": [
                {"super": c.get("superRegionName"), "region": c.get("regionName"),
                 "x": (c.get("location") or {}).get("x"), "y": (c.get("location") or {}).get("y")}
                for c in (m.get("callouts") or [])
            ],
        }
    return out


def uv_swapped(meta: dict, x: float, y: float) -> tuple[float, float]:
    """valorant-api world -> minimap UV (world Y along u, world X along v)."""
    return (
        y * meta["x_multiplier"] + meta["x_scalar_to_add"],
        x * meta["y_multiplier"] + meta["y_scalar_to_add"],
    )


def uv_unswapped(meta: dict, x: float, y: float) -> tuple[float, float]:
    """The naive application of the multipliers (x along u, y along v) — rejected."""
    return (
        x * meta["x_multiplier"] + meta["x_scalar_to_add"],
        y * meta["y_multiplier"] + meta["y_scalar_to_add"],
    )


def _in_bounds_fraction(fn, meta: dict, points: np.ndarray) -> float:
    if points.size == 0:
        return float("nan")
    u, v = fn(meta, points[:, 0], points[:, 1])
    inside = (u >= 0) & (u <= 1) & (v >= 0) & (v <= 1)
    return float(np.mean(inside))


def _kmeans(points: np.ndarray, k: int, iterations: int = 80) -> np.ndarray | None:
    """Deterministic farthest-point seeded k-means (numpy only)."""
    pts = np.asarray(points, dtype=float)
    if len(pts) < k or k < 1:
        return None
    centers = [pts[np.argmin(((pts - pts.mean(0)) ** 2).sum(1))]]
    for _ in range(1, k):
        d = np.min(((pts[:, None, :] - np.array(centers)[None, :, :]) ** 2).sum(2), axis=1)
        centers.append(pts[np.argmax(d)])
    centers_arr = np.array(centers)
    for _ in range(iterations):
        labels = ((pts[:, None, :] - centers_arr[None, :, :]) ** 2).sum(2).argmin(1)
        new = np.array([
            pts[labels == i].mean(0) if (labels == i).any() else centers_arr[i]
            for i in range(k)
        ])
        if np.allclose(new, centers_arr):
            break
        centers_arr = new
    return centers_arr


def _anchors_for_map(rounds: list[dict], meta: dict) -> dict[str, dict[str, Any]]:
    """GRID-derived anchors (spawns, site clusters) matched to API callouts."""
    defenders: list[tuple[float, float]] = []
    attackers: list[tuple[float, float]] = []
    plants: list[tuple[float, float]] = []
    for r in rounds:
        for p in r["players"].values():
            if p.get("x") is None or p.get("y") is None:
                continue
            (defenders if p.get("side") == "defender" else attackers).append((float(p["x"]), float(p["y"])))
        if r.get("plant"):
            plants.append((float(r["plant"]["x"]), float(r["plant"]["y"])))

    spawns_api = {
        (c["super"] or "").split()[0].lower(): (c["x"], c["y"])
        for c in meta["callouts"]
        if c["region"] == "Spawn" and c["super"] in ("Attacker Side", "Defender Side")
    }
    sites_api = [
        (c["super"], (c["x"], c["y"]))
        for c in meta["callouts"]
        if c["region"] == "Site" and c["super"] in ("A", "B", "C")
    ]

    anchors: dict[str, dict[str, Any]] = {"spawns": {}, "sites": {}}

    def add(kind, key, grid_xy, api_xy):
        g = np.array(grid_xy, float)
        a = np.array(api_xy, float)
        uv = uv_swapped(meta, *a)
        anchors[kind][key] = {
            "grid": [round(float(g[0]), 1), round(float(g[1]), 1)],
            "api": [round(float(a[0]), 1), round(float(a[1]), 1)],
            "uv": [round(float(uv[0]), 4), round(float(uv[1]), 4)],
            "residual_cm": round(float(np.hypot(*(g - a))), 0),
        }

    if defenders and "defender" in spawns_api:
        add("spawns", "defender", np.mean(defenders, 0), spawns_api["defender"])
    if attackers and "attacker" in spawns_api:
        add("spawns", "attacker", np.mean(attackers, 0), spawns_api["attacker"])

    site_centers = _kmeans(np.array(plants), len(sites_api)) if plants and sites_api else None
    if site_centers is not None:
        for center in site_centers:
            # match each plant cluster to the API site whose UV is closest
            best = min(
                sites_api,
                key=lambda s: float(np.hypot(*(np.array(uv_swapped(meta, *center)) - np.array(uv_swapped(meta, *s[1]))))),
            )
            add("sites", best[0], center, best[1])
    return anchors


def _anchor_residuals_cm(anchors: dict, meta: dict, to_uv) -> list[tuple[str, float]]:
    out = []
    for kind in ("spawns", "sites"):
        for key, a in anchors[kind].items():
            p = to_uv(meta, *a["grid"])
            q = to_uv(meta, *(a["api"]))
            # uv distance -> cm via the map's own scale
            scale = 1.0 / abs(meta["x_multiplier"])
            out.append((f"{kind}.{key}", float(np.hypot(p[0] - q[0], p[1] - q[1]) * scale)))
    return out


def _summ_residuals(pairs: list[tuple[str, float]]) -> dict[str, Any]:
    vals = [v for _, v in pairs]
    if not vals:
        return {"n": 0, "median_cm": None, "max_cm": None, "per_anchor": {}}
    return {
        "n": len(vals),
        "median_cm": round(float(np.median(vals)), 0),
        "max_cm": round(float(np.max(vals)), 0),
        "per_anchor": {k: round(v, 0) for k, v in pairs},
    }


def _affine_fit(anchors: dict, meta: dict) -> dict[str, Any]:
    """Least-squares affine GRID(x, y) -> minimap UV over the anchor pairs."""
    rows, targets, names = [], [], []
    for kind in ("spawns", "sites"):
        for key, a in anchors[kind].items():
            rows.append([a["grid"][0], a["grid"][1], 1.0])
            targets.append(list(a["uv"]))
            names.append(f"{kind}.{key}")
    if len(rows) < 3:
        return {"available": False, "reason": "need at least 3 anchors"}
    X = np.array(rows, float)
    Y = np.array(targets, float)
    sol, *_ = np.linalg.lstsq(X, Y, rcond=None)  # 3x2
    pred = X @ sol
    resid_cm = np.hypot(*(pred - Y).T) / abs(meta["x_multiplier"])
    return {
        "available": True,
        "matrix": [[round(float(sol[0, 0]), 8), round(float(sol[1, 0]), 8)],
                   [round(float(sol[0, 1]), 8), round(float(sol[1, 1]), 8)]],
        "offset": [round(float(sol[2, 0]), 6), round(float(sol[2, 1]), 6)],
        "anchor_residual_cm": _summ_residuals(list(zip(names, resid_cm))),
    }


def calibrate_map(map_name: str, rounds: list[dict], casts: list[dict], meta: dict | None) -> dict[str, Any]:
    """Calibrate one map from its pool rounds/casts and the API metadata."""
    freeze = np.array([
        (float(p["x"]), float(p["y"]))
        for r in rounds for p in r["players"].values()
        if p.get("x") is not None and p.get("y") is not None
    ])
    plants = np.array([(float(r["plant"]["x"]), float(r["plant"]["y"])) for r in rounds if r.get("plant")])
    cast_pts = np.array([(float(c["x"]), float(c["y"])) for c in casts]) if casts else np.zeros((0, 2))

    if meta is None:
        return {"map": map_name, "method": "schematic-bounds", "status": "fallback",
                "note": "no valorant-api metadata; use the data-derived schematic (GRID bounds)"}

    anchors = _anchors_for_map(rounds, meta)
    res_swap = _summ_residuals(_anchor_residuals_cm(anchors, meta, uv_swapped))
    res_xy = _summ_residuals(_anchor_residuals_cm(anchors, meta, uv_unswapped))
    affine = _affine_fit(anchors, meta)

    frac_swap = _in_bounds_fraction(uv_swapped, meta, freeze)
    frac_xy = _in_bounds_fraction(uv_unswapped, meta, freeze)

    def affine_uv(m, x, y):
        # matrix rows are [du/dx, du/dy] and [dv/dx, dv/dy]
        A = np.array(affine["matrix"])
        b = np.array(affine["offset"])
        xy = np.stack([x, y], axis=-1)
        u = xy[..., 0] * A[0, 0] + xy[..., 1] * A[0, 1] + b[0]
        v = xy[..., 0] * A[1, 0] + xy[..., 1] * A[1, 1] + b[1]
        return u, v

    affine_candidate: dict[str, Any] = {"available": affine.get("available", False)}
    if affine.get("available"):
        affine_candidate.update({
            "matrix": affine["matrix"],
            "offset": affine["offset"],
            "anchor_residual_cm": affine["anchor_residual_cm"],
            "in_bounds_fraction": _in_bounds_fraction(affine_uv, meta, freeze),
        })

    swapped_ok = frac_swap >= ACCEPT_IN_BOUNDS
    outliers = [k for k, v in (res_swap.get("per_anchor") or {}).items() if v > ANCHOR_OUTLIER_CM]
    status = "ok" if swapped_ok and not outliers else ("check" if swapped_ok else "failed")

    return {
        "map": map_name,
        "display_name": meta.get("display_name"),
        "uuid": meta.get("uuid"),
        "icon_url": meta.get("icon_url"),
        "uv": {
            "formula": "u = y*x_multiplier + x_scalar_to_add; v = x*y_multiplier + y_scalar_to_add",
            "x_multiplier": meta["x_multiplier"],
            "y_multiplier": meta["y_multiplier"],
            "x_scalar_to_add": meta["x_scalar_to_add"],
            "y_scalar_to_add": meta["y_scalar_to_add"],
        },
        "method": "api-swapped" if swapped_ok else "failed",
        "status": status,
        "anchors": anchors,
        "candidates": {
            "api-swapped": {
                "accepted": swapped_ok,
                "in_bounds_fraction": round(frac_swap, 4),
                "anchor_residual_cm": res_swap,
            },
            "api-xy": {
                "accepted": False,
                "in_bounds_fraction": round(frac_xy, 4),
                "anchor_residual_cm": res_xy,
                "note": "naive application without the axis swap",
            },
            "anchor-affine": affine_candidate,
        },
        "anchor_outliers": outliers,
        "in_bounds": {
            "freeze_positions": round(frac_swap, 4),
            "plants": round(_in_bounds_fraction(uv_swapped, meta, plants), 4),
            "setup_casts": round(_in_bounds_fraction(uv_swapped, meta, cast_pts), 4) if len(cast_pts) else None,
        },
    }


def calibrate(rounds: list[dict], casts: list[dict] | None = None, derive=None, fetch: bool = False) -> dict[str, Any]:
    """Calibrate every map seen in the pool; writes ``.derive/calibration.json``."""
    derive = derive or common.derive_dir()
    api_maps = load_api_maps(derive, fetch=fetch)
    rounds_by_map: dict[str, list[dict]] = collections.defaultdict(list)
    for r in rounds:
        rounds_by_map[r["map"]].append(r)
    casts_by_map: dict[str, list[dict]] = collections.defaultdict(list)
    for c in casts or []:
        casts_by_map[c["map"]].append(c)

    maps = {}
    for map_name in sorted(rounds_by_map):
        maps[map_name] = calibrate_map(map_name, rounds_by_map[map_name], casts_by_map.get(map_name, []), api_maps.get(map_name))

    doc = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "valorant-api.com/v1/maps (cached in .derive/valorant_maps.json)",
        "transform_note": "world axes are swapped relative to the minimap image: u <- world_y, v <- world_x",
        "thresholds": {"accept_in_bounds": ACCEPT_IN_BOUNDS, "anchor_outlier_cm": ANCHOR_OUTLIER_CM},
        "maps": maps,
    }
    derive.mkdir(parents=True, exist_ok=True)
    (derive / "calibration.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    return doc


def to_uv(calibration_map: dict, x: float, y: float) -> tuple[float, float]:
    """Apply the calibration of one map (as stored in calibration.json)."""
    uv = calibration_map["uv"]
    return (
        y * uv["x_multiplier"] + uv["x_scalar_to_add"],
        x * uv["y_multiplier"] + uv["y_scalar_to_add"],
    )


def load_calibration(derive=None) -> dict[str, Any]:
    path = (derive or common.derive_dir()) / "calibration.json"
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    derive = common.derive_dir()
    rounds: list[dict] = []
    casts: list[dict] = []
    import gzip

    rp = derive / "rounds.jsonl.gz"
    if rp.exists():
        with gzip.open(rp, "rt", encoding="utf-8") as f:
            rounds = [json.loads(line) for line in f]
    cp = derive / "setup_casts.jsonl.gz"
    if cp.exists():
        with gzip.open(cp, "rt", encoding="utf-8") as f:
            casts = [json.loads(line) for line in f]
    doc = calibrate(rounds, casts, derive)
    for name, m in doc["maps"].items():
        if m["method"] == "api-swapped":
            c = m["candidates"]["api-swapped"]
            print(f"{name:9s} {m['status']:5s} in_bounds={c['in_bounds_fraction']:.3f} "
                  f"anchor_med={c['anchor_residual_cm']['median_cm']:.0f}cm max={c['anchor_residual_cm']['max_cm']:.0f}cm "
                  f"(xy in_bounds={m['candidates']['api-xy']['in_bounds_fraction']:.2f}) outliers={m['anchor_outliers']}")
        else:
            print(name, m["method"], m["status"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
