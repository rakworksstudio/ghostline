"""Day 5 — Counter-Strat Compiler & Self-Scout Mirror.

For each ``(team, map)`` defensive playbook this module compiles:

1. **Site exposure** — per site: how often attackers planted there, their win
   rate (with Wilson 95% CI + the Day-4 confidence verdict), how much defender
   setup utility is invested there and an ``exposure_score`` (0–100, higher =
   thinner).  The weakest site is the recommended default target.
2. **Gap Map** — a raster of defender utility coverage (Gaussian kernel over
   all setup casts) and observed attack traffic (sampled along attacker spawn →
   observed plant straight corridors — GRID has no wall geometry, so this is an
   approach *corridor estimate*, labelled as such).  ``gap = traffic × (1 −
   coverage)`` highlights the least-covered entry lanes, reported as the top
   ``gap_lanes`` with coordinates and evidence counts.
3. **Clear Spots** — where attackers actually stood when they cast entry /
   clear utility in the rounds belonging to a top setup cluster (from the
   Day-5 ``attack_casts.jsonl.gz``; when that artifact is absent the compiler
   falls back to observed plant spots of attacker-won rounds).  Each spot has
   ability, agent, purpose, coordinates, n, attacker win rate and evidence
   rounds.
4. **Scout Card** — a printable one-page JSON pack (aggregates only) tying it
   together with ``[n=..]`` claims.  The same compiler runs on Cloud9 (79) and
   Cloud9 GC (3429) as the **Self-Scout Mirror** (``self_scout=true``).

CLI::

    python -m pipeline.counter --print --team 79 --map lotus
    python -m pipeline.counter            # all teams/maps -> .derive/counter.json
"""
from __future__ import annotations

import argparse
import collections
import json
import math
from datetime import datetime, timezone
from typing import Any

import numpy as np

from . import common, confidence, dataset, playbook as playbook_mod

GRID_N = 32
MIN_COUNTER_ROUNDS = 10
GAP_SIGMA_CM = 550.0
LANE_SIGMA_CM = 450.0
LANE_SAMPLE_POINTS = 12
LANE_START_FRACTION = 0.35  # skip the attacker spawn trunk: show the approach near site
LANE_SEP_FRACTION = 0.12
LANE_MAX = 5
LANE_MIN_REL_GAP = 0.15
LANE_THROUGH_RADIUS_CM = 600.0
SPOT_RADIUS_CM = 500.0
TOP_CLUSTERS_FOR_SPOTS = 3
TOP_SPOTS_PER_CLUSTER = 4
MAX_CLEAR_SPOTS = 8
MIRROR_TEAM_IDS = {"79", "3429"}

#: Attacker utility purpose buckets (what a spot is *for*).
PURPOSE_BY_ABILITY: dict[str, str] = {}
for _purpose, _abilities in {
    "info": ("recon-bolt", "owl-drone", "haunt", "prowler", "stealth-drone",
             "trailblazer", "guiding-light", "relay-bolt", "seekers"),
    "destroy": ("shock-bolt", "blast-pack", "razorvine", "snake-bite", "paint-shells",
                "boom-bot", "nanoswarm", "aftershock", "frag-ment", "hot-hands",
                "hunter's-fury", "stars", "fault-line", "gravity-well", "incendiary",
                "nova-pulse", "zero-point", "armageddon", "special-delivery"),
    "vision": ("dark-cover", "toxic-screen", "sky-smoke", "poison-cloud", "cloudburst",
               "cove", "high-tide", "blaze", "viper's-pit", "contingency", "cascade"),
    "flash": ("paranoia", "flashpoint", "blindside", "curveball", "flash-drive",
              "dizzy", "undercut"),
    "space": ("arc-rose", "cyber-cage", "trapwire", "alarmbot", "turret", "shear",
              "gravnet", "sonic-sensor", "trademark", "slow-orb", "headhunter",
              "double-tap", "spycam"),
}.items():
    for _a in _abilities:
        PURPOSE_BY_ABILITY[_a] = _purpose

PURPOSE_CLEARS = {
    "info": "reveals defenders or baits their utility",
    "destroy": "destroys placed utility (tripwire, alarmbot, cage, barrier)",
    "vision": "blocks defender sightlines (spycam, turret, chamber)",
    "flash": "clears close angles and retake positions",
    "space": "stalls or blocks a lane",
    "entry": "entry utility",
}


def ability_purpose(ability: str) -> str:
    return PURPOSE_BY_ABILITY.get(ability, "entry")


# ------------------------------------------------------------------- geometry
def _uv_scale(uv: dict) -> tuple[float, float]:
    return abs(uv.get("x_multiplier") or 0.0) or 1e-9, abs(uv.get("y_multiplier") or 0.0) or 1e-9


def _cast_site(cast: dict, calibration: dict, map_name: str, sites: dict,
               uv: dict) -> str | None:
    """Nearest site anchor for a cast (UV Euclidean, map-normalised)."""
    if not sites:
        return None
    u, v = dataset.uv_from_xy(cast["x"], cast["y"], uv)
    return min(sites, key=lambda s: (sites[s]["uv"][0] - u) ** 2 + (sites[s]["uv"][1] - v) ** 2)


def _round_site(rec: dict, team_casts: list[dict], calibration: dict, map_name: str) -> str | None:
    map_meta = (calibration.get("maps") or {}).get(map_name) or {}
    uv = map_meta.get("uv") or {}
    if not uv:
        return None
    if rec.get("plant"):
        u, v = dataset.uv_from_xy(rec["plant"]["x"], rec["plant"]["y"], uv)
        return dataset.nearest_site(calibration, map_name, u, v)
    if team_casts:
        us = [dataset.uv_from_xy(c["x"], c["y"], uv) for c in team_casts]
        mu = sum(p[0] for p in us) / len(us)
        mv = sum(p[1] for p in us) / len(us)
        return dataset.nearest_site(calibration, map_name, mu, mv)
    return None


# --------------------------------------------------------------- site exposure
def build_site_exposure(team_id: str, team_name: str, map_name: str,
                        defense_rounds: list[dict], casts_by_round: dict,
                        calibration: dict, game_meta: dict[str, dict]) -> dict:
    """Site exposure scores for one (team, map) defensive group."""
    sites = dataset.site_anchors(calibration, map_name)
    map_meta = (calibration.get("maps") or {}).get(map_name) or {}
    uv = map_meta.get("uv") or {}
    if not sites or not uv:
        return {"sites": [], "recommended_site": None, "recommended_reason": None}

    site_totals = {s: {"rounds": 0, "attacked": 0, "attacker_wins": 0,
                       "utility_rounds": 0, "utility_items": 0} for s in sites}
    round_site: dict[tuple, str | None] = {}
    round_casts: dict[tuple, list[dict]] = {}
    for rec in defense_rounds:
        key = dataset.round_key(rec)
        team_casts = [c for c in casts_by_round.get(key, [])
                      if str(c.get("team_id")) == str(team_id)]
        round_casts[key] = team_casts
        site = _round_site(rec, team_casts, calibration, map_name)
        round_site[key] = site
        if site is None:
            continue
        site_totals[site]["rounds"] += 1
        if rec.get("plant"):
            site_totals[site]["attacked"] += 1
            if rec.get("winner_side") == "attacker":
                site_totals[site]["attacker_wins"] += 1
        cast_sites = [_cast_site(c, calibration, map_name, sites, uv) for c in team_casts]
        site_totals[site]["utility_items"] += sum(1 for s in cast_sites if s == site)
        # utility round = at least one setup cast nearer to this site than the rest
        if team_casts:
            nearest = [s for s in cast_sites if s is not None]
            if nearest:
                primary = collections.Counter(nearest).most_common(1)[0][0]
                if primary == site:
                    site_totals[site]["utility_rounds"] += 1

    exposures = []
    for site in sorted(sites):
        t = site_totals[site]
        n_att = t["attacked"]
        wins = t["attacker_wins"]
        rate = (wins / n_att) if n_att else None
        lo, hi = confidence.wilson_interval(wins, n_att) if n_att else (0.0, 1.0)
        cover = (t["utility_rounds"] / t["rounds"]) if t["rounds"] else 0.0
        rate_for_score = rate if rate is not None else 0.5
        score = round(100.0 * (0.55 * (1.0 - cover) + 0.45 * rate_for_score), 1)
        tier = "thin" if score >= 60 else "balanced" if score >= 42 else "stacked"
        observations = []
        for rec in defense_rounds:
            key = dataset.round_key(rec)
            if round_site.get(key) != site or not rec.get("plant"):
                continue
            gm = game_meta.get(str(rec["game_id"]), {})
            observations.append({
                "hit": rec.get("winner_side") == "attacker",
                "series_id": str(rec["series_id"]),
                "game_id": str(rec["game_id"]),
                "patch": gm.get("patch"),
                "precision": _round_precision(round_casts.get(key, [])),
                "order": rec.get("started_ts") or 0.0,
            })
        conf = confidence.assess(observations) if observations else None
        exposures.append({
            "site": site,
            "rounds": t["rounds"],
            "attack_rounds": n_att,
            "attacker_wins": wins,
            "attacker_win_rate": round(rate, 4) if rate is not None else None,
            "wilson95": [round(lo, 4), round(hi, 4)],
            "utility_rounds": t["utility_rounds"],
            "utility_cover_share": round(cover, 4),
            "utility_items": t["utility_items"],
            "exposure_score": score,
            "tier": tier,
            "confidence": conf,
        })

    exposures.sort(key=lambda e: (-e["exposure_score"], -e["attack_rounds"], e["site"]))
    recommended = exposures[0] if exposures else None
    reason = None
    if recommended:
        reason = (f"{recommended['site']} site: exposure {recommended['exposure_score']}/100 "
                  f"({recommended['tier']}) — attackers won {recommended['attacker_wins']}/"
                  f"{recommended['attack_rounds']} planted rounds there, "
                  f"setup utility covers {recommended['utility_cover_share'] * 100:.0f}% "
                  f"of defence rounds.")
    return {"sites": exposures, "recommended_site": recommended["site"] if recommended else None,
            "recommended_reason": reason}


def _round_precision(casts: list[dict]) -> str:
    if not casts:
        return "unknown"
    return collections.Counter(c.get("precision") or "unknown" for c in casts).most_common(1)[0][0]


# ---------------------------------------------------------------------- gap map
def _gauss_kernel(sigma_cells: float) -> np.ndarray:
    sigma_cells = max(sigma_cells, 1e-6)
    radius = max(1, int(math.ceil(sigma_cells * 3.0)))
    xs = np.arange(-radius, radius + 1, dtype=float)
    kernel = np.exp(-0.5 * (xs / sigma_cells) ** 2)
    return kernel / kernel.sum()


def _blur(grid: np.ndarray, sigma_u_cells: float, sigma_v_cells: float) -> np.ndarray:
    ku = _gauss_kernel(sigma_u_cells)
    kv = _gauss_kernel(sigma_v_cells)
    out = np.apply_along_axis(lambda row: np.convolve(row, ku, mode="same"), 1, grid)
    out = np.apply_along_axis(lambda col: np.convolve(col, kv, mode="same"), 0, out)
    return out


def _hist_add(hist: np.ndarray, u: float, v: float, weight: float, n: int) -> None:
    j = min(n - 1, max(0, int(u * n)))
    i = min(n - 1, max(0, int(v * n)))
    hist[i, j] += weight


def _point_segment_distance(px: float, py: float, ax: float, ay: float,
                            bx: float, by: float) -> float:
    dx, dy = bx - ax, by - ay
    if dx == 0 and dy == 0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def _direction_label(u: float, v: float, anchor_u: float, anchor_v: float, target: str) -> str:
    du, dv = u - anchor_u, v - anchor_v
    horiz = "left" if du < -0.06 else "right" if du > 0.06 else None
    vert = "upper" if dv < -0.06 else "lower" if dv > 0.06 else None
    if horiz and vert:
        return f"{vert}-{horiz} approach to {target}"
    if vert:
        return f"{vert} approach to {target}"
    if horiz:
        return f"{horiz} approach to {target}"
    return f"central approach to {target}"


def build_gap_map(team_id: str, map_name: str, defense_rounds: list[dict],
                  casts_by_round: dict, calibration: dict, grid_n: int = GRID_N) -> dict:
    """Coverage / traffic / gap rasters and the top uncovered approach lanes."""
    map_meta = (calibration.get("maps") or {}).get(map_name) or {}
    uv = map_meta.get("uv") or {}
    n = int(grid_n)
    empty = {
        "grid_n": n, "coverage": [0] * (n * n), "traffic": [0] * (n * n),
        "gap": [0] * (n * n), "gap_lanes": [], "max_gap": 0.0,
        "method": "no calibration for map",
    }
    if not uv:
        return empty
    xu, yv = _uv_scale(uv)
    sigma_u = GAP_SIGMA_CM * xu
    sigma_v = GAP_SIGMA_CM * yv
    lane_su = LANE_SIGMA_CM * xu
    lane_sv = LANE_SIGMA_CM * yv

    cover_hist = np.zeros((n, n), dtype=float)
    traffic_hist = np.zeros((n, n), dtype=float)
    spawn_uv = dataset.spawn_anchor(calibration, map_name, "attacker")
    plant_rounds: list[tuple[tuple, float, float, float, float]] = []  # key, spawn xy, plant xy

    for rec in defense_rounds:
        key = dataset.round_key(rec)
        for c in casts_by_round.get(key, []):
            if str(c.get("team_id")) != str(team_id):
                continue
            u, v = dataset.uv_from_xy(c["x"], c["y"], uv)
            weight = confidence.PRECISION_WEIGHT.get(c.get("precision") or "unknown", 0.25)
            _hist_add(cover_hist, u, v, weight, n)
        if rec.get("plant") and spawn_uv is not None:
            pu, pv = dataset.uv_from_xy(rec["plant"]["x"], rec["plant"]["y"], uv)
            for step in range(LANE_SAMPLE_POINTS):
                t = LANE_START_FRACTION + (1.0 - LANE_START_FRACTION) * (
                    (step + 1) / LANE_SAMPLE_POINTS)
                su = spawn_uv[0] + (pu - spawn_uv[0]) * t
                sv = spawn_uv[1] + (pv - spawn_uv[1]) * t
                _hist_add(traffic_hist, su, sv, 1.0 / LANE_SAMPLE_POINTS, n)
            plant_rounds.append((key, *dataset.xy_from_uv(spawn_uv[0], spawn_uv[1], uv),
                                 *dataset.xy_from_uv(pu, pv, uv)))

    coverage = _blur(cover_hist, sigma_u * n, sigma_v * n)
    traffic = _blur(traffic_hist, lane_su * n, lane_sv * n)
    cov_max = float(coverage.max()) if coverage.size else 0.0
    traf_max = float(traffic.max()) if traffic.size else 0.0
    cov_norm = coverage / cov_max if cov_max > 0 else np.zeros_like(coverage)
    traf_norm = traffic / traf_max if traf_max > 0 else np.zeros_like(traffic)
    gap_raw = traf_norm * (1.0 - cov_norm)
    gap_max = float(gap_raw.max()) if gap_raw.size else 0.0
    gap_norm = gap_raw / gap_max if gap_max > 0 else np.zeros_like(gap_raw)

    # --- top gap lanes (non-maximum suppression over the raster) ---
    lanes = []
    sites = dataset.site_anchors(calibration, map_name)
    sep = max(2, int(round(n * LANE_SEP_FRACTION)))
    picked: list[tuple[int, int]] = []
    order = np.argsort(-gap_raw, axis=None, kind="stable")
    for flat_idx in order:
        value = float(gap_raw.flat[flat_idx])
        if value <= 0 or value < LANE_MIN_REL_GAP * gap_max:
            break
        i, j = divmod(int(flat_idx), n)
        if any(abs(i - pi) <= sep and abs(j - pj) <= sep for pi, pj in picked):
            continue
        picked.append((i, j))
        u, v = (j + 0.5) / n, (i + 0.5) / n
        x, y = dataset.xy_from_uv(u, v, uv)
        site = dataset.nearest_site(calibration, map_name, u, v)
        through = sum(1 for _, sx, sy, px, py in plant_rounds
                      if _point_segment_distance(x, y, sx, sy, px, py) <= LANE_THROUGH_RADIUS_CM)
        if site and site in sites:
            anchor = sites[site]["uv"]
            label = _direction_label(u, v, anchor[0], anchor[1], f"{site} site")
        else:
            label = _direction_label(u, v, 0.5, 0.5, "map")
        lanes.append({
            "rank": len(lanes) + 1,
            "u": round(u, 4), "v": round(v, 4),
            "x": round(x, 1), "y": round(y, 1),
            "site": site,
            "label": label,
            "gap": round(float(gap_norm[i, j]), 4),
            "coverage": round(float(cov_norm[i, j]), 4),
            "traffic": round(float(traf_norm[i, j]), 4),
            "rounds_through": through,
        })
        if len(picked) >= LANE_MAX:
            break

    return {
        "grid_n": n,
        "coverage": np.rint(cov_norm * 100).astype(int).flatten().tolist(),
        "traffic": np.rint(traf_norm * 100).astype(int).flatten().tolist(),
        "gap": np.rint(gap_norm * 100).astype(int).flatten().tolist(),
        "gap_lanes": lanes,
        "max_gap": round(gap_max, 6),
        "method": {
            "coverage": "Gaussian kernel over all defender setup casts (sigma %.0f cm), "
                        "precision-weighted, normalised 0-100" % GAP_SIGMA_CM,
            "traffic": "straight-line corridor estimate: attacker spawn -> observed plant, "
                       "last %.0f%% of the corridor (%d samples per planted round), "
                       "sigma %.0f cm, normalised 0-100"
                       % ((1 - LANE_START_FRACTION) * 100, LANE_SAMPLE_POINTS, LANE_SIGMA_CM),
            "gap": "traffic * (1 - coverage), normalised 0-100; straight-line corridors are "
                   "an estimate because GRID has no wall geometry",
            "ordering": "row-major, index = v_row * grid_n + u_col",
        },
    }


# ----------------------------------------------------------------- clear spots
def _spatial_cluster_casts(casts: list[dict], radius_cm: float = SPOT_RADIUS_CM) -> list[dict]:
    """Deterministic greedy spatial clustering (world cm) of one ability's casts."""
    groups: list[dict] = []
    for cast in sorted(casts, key=lambda c: (str(c["series_id"]), str(c["game_id"]),
                                             c["round"], c["t"], str(c.get("player_id")),
                                             c["x"], c["y"])):
        best = None
        for idx, g in enumerate(groups):
            d = math.hypot(cast["x"] - g["cx"], cast["y"] - g["cy"])
            if d <= radius_cm and (best is None or d < best[0]):
                best = (d, idx)
        if best is None:
            groups.append({"cx": cast["x"], "cy": cast["y"], "casts": [cast]})
        else:
            g = groups[best[1]]
            g["casts"].append(cast)
            k = len(g["casts"])
            g["cx"] += (cast["x"] - g["cx"]) / k
            g["cy"] += (cast["y"] - g["cy"]) / k
    return groups


def build_clear_spots(group: dict, round_lookup: dict, attack_by_round: dict,
                      calibration: dict, map_name: str) -> list[dict]:
    """Attack-side clear spots observed against the top setup clusters."""
    map_meta = (calibration.get("maps") or {}).get(map_name) or {}
    uv = map_meta.get("uv") or {}
    clusters = [c for c in group.get("clusters", []) if c["n"] >= 2][:TOP_CLUSTERS_FOR_SPOTS]
    spots: list[dict] = []

    for cluster in clusters:
        member_keys = {(str(r["series_id"]), str(r["game_id"]), int(r["round"]))
                       for r in cluster["rounds"]}
        if not member_keys:
            continue
        by_ability: dict[str, list[dict]] = collections.defaultdict(list)
        for key in sorted(member_keys):
            for cast in attack_by_round.get(key, []):
                by_ability[cast["ability"]].append(cast)

        cluster_spots: list[dict] = []
        if by_ability:
            for ability in sorted(by_ability):
                for bucket in _spatial_cluster_casts(by_ability[ability]):
                    casts = bucket["casts"]
                    rounds = {(str(c["series_id"]), str(c["game_id"]), int(c["round"]))
                              for c in casts}
                    if len(rounds) < 2:
                        continue
                    wins = sum(1 for k in rounds
                               if (round_lookup.get(k) or {}).get("winner_side") == "attacker")
                    u, v = dataset.uv_from_xy(bucket["cx"], bucket["cy"], uv) if uv else (None, None)
                    purpose = ability_purpose(ability)
                    cluster_spots.append({
                        "kind": "cast",
                        "against_setup": cluster["name"],
                        "against_setup_label": cluster["label"],
                        "ability": ability,
                        "character": (casts[0].get("character") or "").lower(),
                        "purpose": purpose,
                        "clears": PURPOSE_CLEARS.get(purpose, PURPOSE_CLEARS["entry"]),
                        "u": round(u, 4) if u is not None else None,
                        "v": round(v, 4) if v is not None else None,
                        "x": round(bucket["cx"], 1), "y": round(bucket["cy"], 1),
                        "n_casts": len(casts),
                        "n_rounds": len(rounds),
                        "attacker_wins": wins,
                        "attacker_win_rate": round(wins / len(rounds), 4),
                        "mean_t_s": round(sum(c["t"] for c in casts) / len(casts), 2),
                        "spread_cm": round(math.sqrt(sum(
                            (c["x"] - bucket["cx"]) ** 2 + (c["y"] - bucket["cy"]) ** 2
                            for c in casts) / len(casts)), 1),
                        "evidence_rounds": [
                            {"series_id": k[0], "game_id": k[1], "round": k[2]}
                            for k in sorted(rounds)[:12]
                        ],
                    })
            cluster_spots.sort(key=lambda s: (-s["n_rounds"], -s["attacker_win_rate"],
                                              s["ability"], s["x"], s["y"]))
            cluster_spots = cluster_spots[:TOP_SPOTS_PER_CLUSTER]
        else:
            # fallback: where attackers planted and won against this setup
            bucket: dict[tuple, list[dict]] = collections.defaultdict(list)
            for k in member_keys:
                rec = round_lookup.get(k)
                if rec and rec.get("plant") and rec.get("winner_side") == "attacker":
                    bucket[(int(rec["plant"]["x"]) // 500, int(rec["plant"]["y"]) // 500)].append(rec)
            for _, recs in sorted(bucket.items()):
                if len(recs) < 2:
                    continue
                mx = sum(r["plant"]["x"] for r in recs) / len(recs)
                my = sum(r["plant"]["y"] for r in recs) / len(recs)
                u, v = dataset.uv_from_xy(mx, my, uv) if uv else (None, None)
                cluster_spots.append({
                    "kind": "plant_spot", "against_setup": cluster["name"],
                    "against_setup_label": cluster["label"], "ability": "plant",
                    "character": None, "purpose": "plant",
                    "clears": "plant position attackers reached against this setup",
                    "u": round(u, 4) if u is not None else None,
                    "v": round(v, 4) if v is not None else None,
                    "x": round(mx, 1), "y": round(my, 1),
                    "n_casts": len(recs), "n_rounds": len(recs),
                    "attacker_wins": len(recs), "attacker_win_rate": 1.0,
                    "mean_t_s": None, "spread_cm": None,
                    "evidence_rounds": [
                        {"series_id": str(r["series_id"]), "game_id": str(r["game_id"]),
                         "round": r["round"]} for r in sorted(
                            recs, key=lambda r: (r["series_id"], r["game_id"], r["round"]))[:12]
                    ],
                })
            cluster_spots.sort(key=lambda s: (-s["n_rounds"], s["x"], s["y"]))
            cluster_spots = cluster_spots[:TOP_SPOTS_PER_CLUSTER]
        spots.extend(cluster_spots)

    spots.sort(key=lambda s: (-s["n_rounds"], -s["attacker_win_rate"], s["against_setup"],
                              s["ability"], s["x"], s["y"]))
    return spots[:MAX_CLEAR_SPOTS]


# ------------------------------------------------------------------ scout card
def _scope(defense_rounds: list[dict], group: dict, game_meta: dict[str, dict],
           series_ids: set[str]) -> dict:
    events = sorted({game_meta.get(str(r["game_id"]), {}).get("event") for r in defense_rounds}
                    - {None})
    patches = sorted({game_meta.get(str(r["game_id"]), {}).get("patch") for r in defense_rounds}
                     - {None}, key=dataset.patch_key)
    dates = sorted((r.get("started_at") or "")[:10] for r in defense_rounds if r.get("started_at"))
    return {
        "defense_rounds": len(defense_rounds),
        "rounds_with_setup": group["rounds_with_setup"],
        "series_n": len(series_ids),
        "events": events,
        "patches": patches,
        "date_range": [dates[0], dates[-1]] if dates else None,
        "precision_mix": group.get("precision_mix", {}),
    }


def _headline(team_name: str, map_name: str, group: dict, self_scout: bool) -> str:
    prefix = "Self-Scout Mirror — " if self_scout else ""
    clusters = group.get("clusters", [])
    if not clusters:
        return (f"{prefix}{team_name} on {map_name}: no repeatable setup cluster "
                f"({group['rounds_with_setup']} setup rounds).")
    top = clusters[0]
    conf = top["confidence"]
    lo, hi = conf["wilson95"]
    verdict = conf["verdict"].replace("_", " ")
    return (f"{prefix}{team_name} on {map_name.title()}: {top['name']} ({top['label']}) "
            f"appears in {top['n']}/{group['rounds_with_setup']} setup rounds "
            f"({top['frequency'] * 100:.0f}%, 95% CI {lo * 100:.0f}–{hi * 100:.0f}%), "
            f"across {top['series_spread']} series — {verdict}.")


def _evidence_rounds(cluster: dict, limit: int = 12) -> list[dict]:
    return [{k: r.get(k) for k in ("series_id", "game_id", "game_number", "round", "date",
                                   "event", "patch", "precision", "defender_won",
                                   "plant_site", "similarity")}
            for r in cluster["rounds"][:limit]]


def build_scout_card(group: dict, exposure: dict, gap: dict, spots: list[dict],
                     defense_rounds: list[dict], calibration: dict,
                     game_meta: dict[str, dict], generated_at: str | None = None) -> dict:
    team_id = str(group["team_id"])
    team_name = group["team_name"]
    map_name = group["map"]
    self_scout = team_id in MIRROR_TEAM_IDS
    map_display = ((calibration.get("maps") or {}).get(map_name) or {}).get("display_name") \
        or map_name.title()
    series_ids = {str(r["series_id"]) for r in defense_rounds}
    clusters = group.get("clusters", [])

    top_setups = []
    for c in clusters[:3]:
        conf = c["confidence"]
        top_setups.append({
            "name": c["name"],
            "label": c["label"],
            "n": c["n"],
            "frequency": c["frequency"],
            "round_share": c["round_share"],
            "series_spread": c["series_spread"],
            "site": c["site"],
            "confidence": conf,
            "items": c["items"][:6],
            "medoid": c["medoid"],
            "evidence_rounds": _evidence_rounds(c),
        })

    claims = []
    for c in clusters[:3]:
        conf = c["confidence"]
        claims.append({
            "kind": "setup_frequency",
            "claim": (f"{team_name} {map_name.title()} {c['name']} ({c['label']}): "
                      f"{c['n']}/{group['rounds_with_setup']} setup rounds "
                      f"({c['frequency'] * 100:.0f}%) across {c['series_spread']} series"),
            "n": conf["n"], "k": conf["hits"], "share": conf["share"],
            "wilson95": conf["wilson95"], "verdict": conf["verdict"],
            "flags": conf["flags"], "answer": conf["answer"],
        })
    for site in exposure.get("sites", []):
        if not site.get("confidence"):
            continue
        conf = site["confidence"]
        claims.append({
            "kind": "site_attack_win_rate",
            "claim": (f"{site['site']} site: attackers won {site['attacker_wins']}/"
                      f"{site['attack_rounds']} planted rounds, exposure "
                      f"{site['exposure_score']}/100 ({site['tier']})"),
            "n": conf["n"], "k": conf["hits"], "share": conf["share"],
            "wilson95": conf["wilson95"], "verdict": conf["verdict"],
            "flags": conf["flags"], "answer": conf["answer"],
        })
    if gap.get("gap_lanes"):
        lane = gap["gap_lanes"][0]
        claims.append({
            "kind": "gap_lane",
            "claim": (f"Least-covered approach lane: {lane['label']} "
                      f"(gap {lane['gap'] * 100:.0f}/100, coverage {lane['coverage'] * 100:.0f}, "
                      f"{lane['rounds_through']} planted rounds through it)"),
            "n": lane["rounds_through"], "k": None, "share": None,
            "wilson95": None, "verdict": None,
            "flags": ["corridor_estimate"],
            "answer": "Straight-line corridor estimate (no wall geometry in GRID).",
        })

    other_setups = [{
        "name": c["name"], "label": c["label"], "n": c["n"],
        "frequency": c["frequency"], "series_spread": c["series_spread"],
        "site": c["site"], "verdict": c["confidence"]["verdict"],
        "wilson95": c["confidence"]["wilson95"],
        "flags": c["confidence"]["flags"],
    } for c in clusters[3:]]

    return {
        "card_version": 1,
        "team": {"id": team_id, "name": team_name},
        "map": map_name,
        "map_display": map_display,
        "self_scout": self_scout,
        "mirror": "self_scout" if self_scout else "opponent",
        "generated_at": generated_at,
        "scope": _scope(defense_rounds, group, game_meta, series_ids),
        "headline": _headline(team_name, map_name, group, self_scout),
        "top_setups": top_setups,
        "other_setups": other_setups,
        "unclustered": {"n": group.get("unclustered", {}).get("n", 0),
                        "share_of_setup_rounds": group.get("unclustered", {}).get(
                            "share_of_setup_rounds", 0.0)},
        "site_exposure": exposure.get("sites", []),
        "recommended_site": exposure.get("recommended_site"),
        "recommended_reason": exposure.get("recommended_reason"),
        "gap_map": gap,
        "clear_spots": spots,
        "claims": claims,
        "confidence_method": {
            "wilson": "Wilson score 95% interval",
            "split_half": "first vs second half of chronological rounds",
            "concentration": "single-series warning when >=60% of hits come from one series",
            "precision_weights": confidence.PRECISION_WEIGHT,
            "patch_drift": "two-proportion z test (p<0.05, |diff|>=15%p) between patch groups",
        },
    }


# ---------------------------------------------------------- per-group compiler
def build_counter_for_group(group: dict, defense_rounds: list[dict],
                            casts_by_round: dict, attack_by_round: dict,
                            round_lookup: dict, calibration: dict,
                            game_meta: dict[str, dict],
                            generated_at: str | None = None) -> dict:
    exposure = build_site_exposure(group["team_id"], group["team_name"], group["map"],
                                   defense_rounds, casts_by_round, calibration, game_meta)
    gap = build_gap_map(group["team_id"], group["map"], defense_rounds,
                        casts_by_round, calibration)
    spots = build_clear_spots(group, round_lookup, attack_by_round, calibration, group["map"])
    card = build_scout_card(group, exposure, gap, spots, defense_rounds,
                            calibration, game_meta, generated_at)
    return {
        "team_id": group["team_id"], "team_name": group["team_name"],
        "map": group["map"], "self_scout": card["self_scout"],
        "site_exposure": exposure,
        "gap_map": gap,
        "clear_spots": spots,
        "scout_card": card,
    }


def build_counter(playbook: dict | None = None, rounds: list[dict] | None = None,
                  casts: list[dict] | None = None, attack_casts: list[dict] | None = None,
                  calibration: dict | None = None, index: dict | None = None,
                  derive_dir=None, team_ids: list[str] | None = None,
                  maps: list[str] | None = None,
                  min_rounds: int = MIN_COUNTER_ROUNDS,
                  grid_n: int = GRID_N) -> dict:
    """Compile counter-strat packs for every (team, map) in a playbook."""
    playbook = playbook if playbook is not None else playbook_mod.build_playbook(
        derive_dir=derive_dir, team_ids=team_ids, maps=maps)
    rounds = rounds if rounds is not None else dataset.load_rounds(derive_dir)
    casts = casts if casts is not None else dataset.load_casts(derive_dir)
    attack_casts = attack_casts if attack_casts is not None else dataset.load_attack_casts(derive_dir)
    calibration = calibration if calibration is not None else dataset.load_calibration(derive_dir)
    index = index if index is not None else dataset.load_index(derive_dir)
    index_games = dataset.game_meta(index)

    team_filter = {str(t) for t in team_ids} if team_ids else None
    casts_by_round: dict[tuple, list[dict]] = collections.defaultdict(list)
    for c in casts:
        casts_by_round[dataset.round_key(c)].append(c)
    attack_by_round: dict[tuple, list[dict]] = collections.defaultdict(list)
    for c in attack_casts:
        attack_by_round[dataset.round_key(c)].append(c)

    round_lookup: dict[tuple, dict] = {dataset.round_key(r): r for r in rounds}
    by_team_map: dict[tuple[str, str], list[dict]] = collections.defaultdict(list)
    for rec in rounds:
        teams = rec.get("teams") or {}
        defenders = [str(tid) for tid, t in teams.items() if t.get("side") == "defender"]
        if len(defenders) != 1:
            continue
        tid = defenders[0]
        if team_filter and tid not in team_filter:
            continue
        if maps and rec.get("map") not in maps:
            continue
        by_team_map[(tid, rec.get("map"))].append(rec)

    out_teams: dict[str, dict] = {}
    for tid, team_obj in (playbook.get("teams") or {}).items():
        if team_filter and str(tid) not in team_filter:
            continue
        for map_name, group in (team_obj.get("maps") or {}).items():
            if maps and map_name not in maps:
                continue
            if group.get("defense_rounds", 0) < min_rounds:
                continue
            defense_rounds = sorted(by_team_map.get((str(tid), map_name), []),
                                    key=dataset.round_order)
            entry = build_counter_for_group(
                group, defense_rounds, casts_by_round, attack_by_round, round_lookup,
                calibration, index_games, generated_at=playbook.get("generated_at"))
            out_teams.setdefault(str(tid), {"team_id": str(tid), "name": team_obj["name"],
                                            "maps": {}})
            out_teams[str(tid)]["maps"][map_name] = entry

    for tid, team in out_teams.items():
        team["maps"] = {m: team["maps"][m] for m in sorted(team["maps"])}

    cards = [entry for team in out_teams.values() for entry in team["maps"].values()]
    summary = {
        "team_maps": len(cards),
        "teams": len(out_teams),
        "self_scout_cards": sum(1 for c in cards if c["self_scout"]),
        "gap_lanes": sum(len(c["gap_map"].get("gap_lanes", [])) for c in cards),
        "clear_spots": sum(len(c["clear_spots"]) for c in cards),
        "uncovered_gap_cards": sum(1 for c in cards if c["gap_map"].get("gap_lanes")),
        "clear_spot_kinds": dict(collections.Counter(
            s.get("kind") for c in cards for s in c["clear_spots"])),
    }
    return {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "method": {
            "grid_n": grid_n,
            "gap_sigma_cm": GAP_SIGMA_CM,
            "lane_sigma_cm": LANE_SIGMA_CM,
            "spot_radius_cm": SPOT_RADIUS_CM,
            "min_rounds": min_rounds,
            "exposure_formula": "100 * (0.55 * (1 - utility_cover_share) + 0.45 * attacker_win_rate)",
            "corridor_note": "GRID has no wall geometry: traffic lanes are straight-line "
                             "spawn->plant corridor estimates",
        },
        "teams": out_teams,
        "summary": summary,
    }


def get_card(counter: dict, team: str, map_name: str) -> dict | None:
    for tid, team_obj in (counter.get("teams") or {}).items():
        if str(team) not in (str(tid), str(team_obj.get("name"))):
            continue
        entry = (team_obj.get("maps") or {}).get(map_name)
        return entry["scout_card"] if entry else None
    return None


def _print_entry(entry: dict) -> None:
    card = entry["scout_card"]
    print(f"# {card['team']['name']} on {card['map']}  mirror={card['self_scout']}")
    print("  headline:", card["headline"])
    exposure = card["site_exposure"]
    for s in exposure:
        print(f"  site {s['site']}: exposure {s['exposure_score']:5.1f} [{s['tier']:8s}] "
              f"attacked {s['attack_rounds']} (ATK win {s['attacker_win_rate']}), "
              f"cover {s['utility_cover_share'] * 100:4.1f}%")
    print("  recommended:", card["recommended_site"], "-", card["recommended_reason"])
    for lane in card["gap_map"].get("gap_lanes", [])[:3]:
        print(f"  gap lane: {lane['label']} gap={lane['gap'] * 100:4.0f} "
              f"cov={lane['coverage'] * 100:3.0f} traffic={lane['traffic'] * 100:3.0f} "
              f"rounds_through={lane['rounds_through']}")
    for spot in card["clear_spots"][:4]:
        print(f"  clear spot: {spot['against_setup']} {spot['ability']} ({spot['purpose']}) "
              f"n={spot['n_rounds']} win={spot['attacker_win_rate'] * 100:3.0f}% "
              f"xy=({spot['x']:.0f},{spot['y']:.0f})")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Compile GHOSTLINE Counter-Strat Scout Cards")
    ap.add_argument("--out", default=None, help="output JSON (default <derive>/counter.json)")
    ap.add_argument("--team", action="append", default=None, help="team id or name filter")
    ap.add_argument("--map", dest="maps", action="append", default=None)
    ap.add_argument("--print", dest="do_print", action="store_true")
    ap.add_argument("--grid", type=int, default=GRID_N)
    ap.add_argument("--min-rounds", type=int, default=MIN_COUNTER_ROUNDS)
    args = ap.parse_args(argv)

    rounds = dataset.load_rounds()
    known = {}
    for rec in rounds:
        for tid, t in (rec.get("teams") or {}).items():
            known.setdefault(str(tid), t.get("name"))
    team_filter = args.team
    if team_filter:
        resolved = []
        for token in team_filter:
            if token in known:
                resolved.append(token)
            else:
                resolved.extend([tid for tid, name in known.items() if name == token])
        team_filter = resolved

    playbook = playbook_mod.build_playbook(team_ids=team_filter, maps=args.maps)
    counter = build_counter(playbook=playbook, team_ids=team_filter, maps=args.maps,
                            min_rounds=args.min_rounds, grid_n=args.grid)
    out = args.out or str(common.derive_dir() / "counter.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(counter, fh, ensure_ascii=False, separators=(",", ":"))
    print("summary:", json.dumps(counter["summary"]))
    print("wrote", out)
    if args.do_print:
        for team in counter["teams"].values():
            for entry in team["maps"].values():
                _print_entry(entry)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
