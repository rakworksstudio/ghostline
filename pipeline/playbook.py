"""Day 3 — Playbook: cluster each (team, map) defence into named recurring setups.

A round's **setup signature** is the multiset of defender setup casts in the
first 25 s after freeze time (ability + placed/thrown kind + minimap UV +
the casting agent's role).  Two rounds are compared with a tolerant,
deterministic Jaccard: utility pieces match when they are the same ability and
kind and lie within **2.5 m** of each other (UV tolerance derived per map from
the Day-2 calibration multipliers); roles add a small 15% weight.

Rounds are clustered per ``(team_id, map)`` in chronological order (greedy
leader pass, then one medoid refinement pass), so the same `.derive/` inputs
always give the same clusters and the same ``Setup A / B / C ...`` names
(ordered by size, then first appearance).  Every named cluster carries its
``n``, ``frequency`` (share of defence rounds that placed any setup utility),
series spread and the Day-4 confidence assessment.

CLI::

    python -m pipeline.playbook                 # all teams/maps -> .derive/playbook.json
    python -m pipeline.playbook --team 79 --map lotus --print
"""
from __future__ import annotations

import argparse
import collections
import json
import math
from datetime import datetime, timezone
from typing import Any

from . import common, confidence, dataset

#: Position tolerance for "the same utility piece" (2.5 m, PLAN.md 4.2).
TOLERANCE_CM = 250.0
#: Combined similarity needed to join a cluster.
SIM_THRESHOLD = 0.40
#: Weight of the caster-role Jaccard term (utility Jaccard gets 1 - this).
ROLE_WEIGHT = 0.15
#: A cluster must appear in at least this many rounds to earn a Setup A/B/... name.
MIN_NAMED_ROUNDS = 2
#: Maximum aggregate items listed per cluster (top by round share).
MAX_CLUSTER_ITEMS = 6

ROLE_BY_CHARACTER: dict[str, str] = {}
for _role, _chars in {
    "duelist": ("jett", "phoenix", "reyna", "raze", "yoru", "neon", "iso", "waylay"),
    "initiator": ("sova", "breach", "skye", "kay/o", "fade", "gekko", "tejo"),
    "controller": ("brimstone", "viper", "omen", "astra", "harbor", "clove"),
    "sentinel": ("cypher", "killjoy", "sage", "chamber", "deadlock", "vyse"),
}.items():
    for _c in _chars:
        ROLE_BY_CHARACTER[_c] = _role

ABILITY_LABEL: dict[str, str] = {
    "trapwire": "Cypher trip", "cyber-cage": "Cypher cage", "spycam": "Cypher cam",
    "alarmbot": "Killjoy bot", "nanoswarm": "Killjoy swarm", "turret": "Killjoy turret",
    "arc-rose": "Vyse rose", "shear": "Vyse shear", "razorvine": "Vyse vine",
    "trademark": "Chamber trap", "sonic-sensor": "Deadlock sensor",
    "gravnet": "Deadlock net", "barrier-mesh": "Deadlock wall",
    "barrier-orb": "Sage wall", "recon-bolt": "Sova recon", "owl-drone": "Sova drone",
    "haunt": "Fade haunt", "cove": "Harbor cove", "high-tide": "Harbor wall",
    "toxic-screen": "Viper wall", "dark-cover": "Omen smoke",
}


def character_role(character: str | None) -> str:
    return ROLE_BY_CHARACTER.get((character or "").lower(), "unknown")


def ability_label(ability: str) -> str:
    return ABILITY_LABEL.get(ability, ability)


# ----------------------------------------------------------------- signatures
def uv_tolerance(map_meta: dict, tolerance_cm: float = TOLERANCE_CM) -> tuple[float, float]:
    """Per-map UV tolerance equivalent to ``tolerance_cm`` centimetres."""
    uv = (map_meta or {}).get("uv") or {}
    xm = abs(uv.get("x_multiplier") or 0.0)
    ym = abs(uv.get("y_multiplier") or 0.0)
    if xm == 0.0 or ym == 0.0:
        return 0.02, 0.02
    return tolerance_cm * xm, tolerance_cm * ym


def items_from_casts(casts: list[dict], team_id: str, map_meta: dict) -> list[dict]:
    """Setup-cast signature items of one defence round for ``team_id``."""
    uv = (map_meta or {}).get("uv") or {}
    if not uv:
        return []
    items = []
    for c in casts:
        if str(c.get("team_id")) != str(team_id):
            continue
        u = c["y"] * uv["x_multiplier"] + uv["x_scalar_to_add"]
        v = c["x"] * uv["y_multiplier"] + uv["y_scalar_to_add"]
        items.append({
            "ability": c["ability"], "kind": c["kind"],
            "role": character_role(c.get("character")),
            "character": (c.get("character") or "").lower(),
            "player_id": str(c.get("player_id")),
            "u": u, "v": v, "x": c["x"], "y": c["y"], "t": c.get("t", 0.0),
        })
    items.sort(key=lambda i: (i["t"], i["player_id"], i["ability"], i["u"], i["v"]))
    return items


def _pairs(a_items: list[dict], b_items: list[dict], tol_u: float, tol_v: float) -> list[tuple]:
    """Candidate matching pairs sorted by UV-normalised distance (deterministic)."""
    pairs = []
    for i, a in enumerate(a_items):
        for j, b in enumerate(b_items):
            if a["ability"] != b["ability"] or a["kind"] != b["kind"]:
                continue
            d2 = ((a["u"] - b["u"]) / tol_u) ** 2 + ((a["v"] - b["v"]) / tol_v) ** 2
            if d2 <= 1.0:
                pairs.append((round(d2, 9), i, j))
    pairs.sort()
    return pairs


def _greedy_match(pairs: list[tuple]) -> list[tuple[int, int]]:
    used_a: set[int] = set()
    used_b: set[int] = set()
    matched: list[tuple[int, int]] = []
    for _, i, j in pairs:
        if i in used_a or j in used_b:
            continue
        used_a.add(i)
        used_b.add(j)
        matched.append((i, j))
    return matched


def similarity(a_items: list[dict], b_items: list[dict], tol_u: float, tol_v: float,
               role_weight: float = ROLE_WEIGHT) -> dict:
    """Tolerant Jaccard similarity between two round setup signatures."""
    if not a_items and not b_items:
        return {"similarity": 0.0, "utility_jaccard": 0.0, "role_jaccard": 0.0,
                "matched": 0}
    matched = len(_greedy_match(_pairs(a_items, b_items, tol_u, tol_v)))
    union = len(a_items) + len(b_items) - matched
    util = matched / union if union else 0.0
    roles_a = {i["role"] for i in a_items}
    roles_b = {i["role"] for i in b_items}
    role_union = roles_a | roles_b
    role_j = len(roles_a & roles_b) / len(role_union) if role_union else 0.0
    combined = (1.0 - role_weight) * util + role_weight * role_j if union else 0.0
    return {"similarity": round(combined, 4), "utility_jaccard": round(util, 4),
            "role_jaccard": round(role_j, 4), "matched": matched}


# ------------------------------------------------------------------ clustering
def cluster_signatures(items_by_round: list[list[dict]], tol_u: float, tol_v: float,
                       threshold: float = SIM_THRESHOLD,
                       role_weight: float = ROLE_WEIGHT) -> list[list[int]]:
    """Deterministic clustering of round signatures -> list of member index lists.

    Pass 1: greedy leader clustering in input (chronological) order.
    Pass 2: one medoid refinement pass (the medoid is the member with the
    highest sum of similarities, ties -> earliest round).  Clusters are returned
    sorted by size desc, then first (earliest) member index.
    """
    n = len(items_by_round)
    cache: dict[tuple[int, int], float] = {}

    def sim(i: int, j: int) -> float:
        if i == j:
            return 1.0
        key = (i, j) if i < j else (j, i)
        if key not in cache:
            cache[key] = similarity(items_by_round[i], items_by_round[j],
                                    tol_u, tol_v, role_weight)["similarity"]
        return cache[key]

    def medoid(members: list[int]) -> int:
        if len(members) == 1:
            return members[0]
        best, best_score = members[0], -1.0
        for m in members:
            score = sum(sim(m, o) for o in members)
            if score > best_score + 1e-12:
                best, best_score = m, score
        return best

    clusters: list[list[int]] = []
    for i in range(n):
        best_ci, best_s = None, -1.0
        for ci, members in enumerate(clusters):
            s = sim(i, members[0])
            if s >= threshold and s > best_s:
                best_ci, best_s = ci, s
        if best_ci is None:
            clusters.append([i])
        else:
            clusters[best_ci].append(i)

    if n > 1 and clusters:
        medoids = [medoid(members) for members in clusters]
        buckets: dict[int, list[int]] = {}
        singletons: list[list[int]] = []
        for i in range(n):
            best_ci, best_s = None, -1.0
            for ci, med in enumerate(medoids):
                s = sim(i, med)
                if s >= threshold and s > best_s:
                    best_ci, best_s = ci, s
            if best_ci is None:
                singletons.append([i])
            else:
                buckets.setdefault(best_ci, []).append(i)
        clusters = [members for _, members in sorted(buckets.items())] + singletons

    for members in clusters:
        members.sort()
    clusters.sort(key=lambda members: (-len(members), members[0]))
    return clusters


# --------------------------------------------------------------- cluster output
def _cm_distance_cm(du: float, dv: float, uv: dict) -> float:
    xm = abs(uv.get("x_multiplier") or 0.0) or 1e-9
    ym = abs(uv.get("y_multiplier") or 0.0) or 1e-9
    dy_cm = du / xm            # u runs along world y
    dx_cm = dv / ym            # v runs along world x
    return math.hypot(dx_cm, dy_cm)


def _aggregate_items(member_items: list[list[dict]], anchor_items: list[dict],
                     tol_u: float, tol_v: float, uv: dict) -> list[dict]:
    """Centroid items of a cluster, anchored on the medoid's setup pieces."""
    n = len(member_items)
    result: list[dict] = []
    leftovers: list[list[dict]] = []
    anchors = [dict(a) for a in anchor_items]
    per_anchor: list[dict] = [{"rounds": set(), "items": []} for _ in anchors]

    for r_idx, items in enumerate(member_items):
        remaining = list(items)
        for ai, anchor in enumerate(anchors):
            best = None
            for k, item in enumerate(remaining):
                if item["ability"] != anchor["ability"] or item["kind"] != anchor["kind"]:
                    continue
                d2 = ((item["u"] - anchor["u"]) / tol_u) ** 2 + ((item["v"] - anchor["v"]) / tol_v) ** 2
                if d2 <= 1.0 and (best is None or d2 < best[0]):
                    best = (d2, k)
            if best is not None:
                per_anchor[ai]["rounds"].add(r_idx)
                per_anchor[ai]["items"].append(remaining.pop(best[1]))
        for item in remaining:
            placed = False
            for group in leftovers:
                ref = group[0]
                if ref["ability"] != item["ability"] or ref["kind"] != item["kind"]:
                    continue
                d2 = ((item["u"] - ref["u"]) / tol_u) ** 2 + ((item["v"] - ref["v"]) / tol_v) ** 2
                if d2 <= 1.0:
                    group.append(item)
                    placed = True
                    break
            if not placed:
                leftovers.append([item])

    def summarise(rounds: set[int], items: list[dict], ability: str, kind: str) -> dict:
        n_items = len(items)
        mu = sum(i["u"] for i in items) / n_items
        mv = sum(i["v"] for i in items) / n_items
        mx = sum(i["x"] for i in items) / n_items
        my = sum(i["y"] for i in items) / n_items
        spread = math.sqrt(sum(_cm_distance_cm(i["u"] - mu, i["v"] - mv, uv) ** 2
                               for i in items) / n_items)
        return {
            "ability": ability, "kind": kind, "label": ability_label(ability),
            "role": items[0]["role"],
            "share": round(len(rounds) / n, 4),
            "n_rounds": len(rounds), "n_casts": n_items,
            "u": round(mu, 4), "v": round(mv, 4),
            "x": round(mx, 1), "y": round(my, 1),
            "mean_t_s": round(sum(i["t"] for i in items) / n_items, 2),
            "spread_cm": round(spread, 1),
        }

    for ai, anchor in enumerate(anchors):
        if per_anchor[ai]["items"]:
            result.append(summarise(per_anchor[ai]["rounds"], per_anchor[ai]["items"],
                                    anchor["ability"], anchor["kind"]))
    for group in leftovers:
        g_ids = {id(x) for x in group}
        ref = group[0]
        member_rounds = set()
        for r_idx, items in enumerate(member_items):
            if any(id(it) in g_ids for it in items):
                member_rounds.add(r_idx)
        if len(member_rounds) / n >= 0.25:
            result.append(summarise(member_rounds, group, ref["ability"], ref["kind"]))
    result.sort(key=lambda it: (-it["share"], -it["n_casts"], it["ability"], it["kind"]))
    return result[:MAX_CLUSTER_ITEMS]


def _round_ref(rec: dict, meta: dict, precision: str | None,
               plant_site: str | None, similarity_to_medoid: float | None = None,
               extra: dict | None = None) -> dict:
    ref = {
        "series_id": str(rec["series_id"]),
        "game_id": str(rec["game_id"]),
        "game_number": rec.get("game_number"),
        "round": rec["round"],
        "date": (rec.get("started_at") or "")[:10],
        "event": meta.get("event"),
        "patch": meta.get("patch"),
        "precision": precision,
        "defender_won": rec.get("winner_side") == "defender",
        "plant_site": plant_site,
    }
    if similarity_to_medoid is not None:
        ref["similarity"] = similarity_to_medoid
    if extra:
        ref.update(extra)
    return ref


def _plant_site(rec: dict, calibration: dict, map_name: str) -> str | None:
    plant = rec.get("plant")
    if not plant:
        return None
    map_meta = (calibration.get("maps") or {}).get(map_name) or {}
    uv = map_meta.get("uv")
    if not uv:
        return None
    u, v = dataset.uv_from_xy(plant.get("x"), plant.get("y"), uv)
    return dataset.nearest_site(calibration, map_name, u, v)


def _label_for(items: list[dict], site: str | None) -> str:
    labels: list[str] = []
    for it in items:
        if it["label"] not in labels:
            labels.append(it["label"])
        if len(labels) == 2:
            break
    if not labels:
        text = "No setup utility"
    elif len(labels) == 1:
        text = labels[0]
        if len(items) > 1 and items[1]["ability"] == items[0]["ability"]:
            text += f" ×{min(3, len(items))}"
    else:
        text = " + ".join(labels)
    return f"{text} → {site}" if site else text


def _precision_of_round(casts: list[dict]) -> str:
    if not casts:
        return "unknown"
    counts = collections.Counter(c.get("precision") or "unknown" for c in casts)
    return counts.most_common(1)[0][0]


def build_group(team_id: str, team_name: str, map_name: str,
                defense_rounds: list[dict], casts_by_round: dict[tuple, list[dict]],
                calibration: dict, game_meta: dict[str, dict],
                min_named_rounds: int = MIN_NAMED_ROUNDS,
                threshold: float = SIM_THRESHOLD) -> dict:
    """Cluster one (team, map) defence group.  ``defense_rounds`` must be chronological."""
    map_meta = (calibration.get("maps") or {}).get(map_name) or {}
    uv = map_meta.get("uv") or {}
    tol_u, tol_v = uv_tolerance(map_meta)

    # rounds that placed at least one setup utility
    setup_rounds: list[dict] = []
    items_by_round: list[list[dict]] = []
    precision_by_round: list[str] = []
    for rec in defense_rounds:
        rcasts = casts_by_round.get(dataset.round_key(rec), [])
        items = items_from_casts(rcasts, team_id, map_meta)
        if items:
            setup_rounds.append(rec)
            items_by_round.append(items)
            precision_by_round.append(_precision_of_round(rcasts))

    defense_n = len(defense_rounds)
    setup_n = len(setup_rounds)
    group: dict[str, Any] = {
        "team_id": str(team_id),
        "team_name": team_name,
        "map": map_name,
        "defense_rounds": defense_n,
        "rounds_with_setup": setup_n,
        "no_setup_rounds": defense_n - setup_n,
        "precision_mix": dict(collections.Counter(precision_by_round)),
        "clusters": [],
        "unclustered": {"n": 0, "share_of_setup_rounds": 0.0, "rounds": []},
        "named_rounds": 0,
        "named_share_of_setup_rounds": 0.0,
    }
    if setup_n == 0:
        return group

    member_lists = cluster_signatures(items_by_round, tol_u, tol_v, threshold)
    plant_sites = [_plant_site(rec, calibration, map_name) for rec in setup_rounds]

    named_count = 0
    unclustered_rounds: list[dict] = []
    # chronological order value for confidence = index among all defence rounds
    order_index = {dataset.round_key(rec): i for i, rec in enumerate(defense_rounds)}
    obs_template = []
    for rec, prec in zip(setup_rounds, precision_by_round):
        gm = game_meta.get(str(rec["game_id"]), {})
        obs_template.append({
            "series_id": str(rec["series_id"]),
            "game_id": str(rec["game_id"]),
            "patch": gm.get("patch"),
            "precision": prec,
            "order": order_index[dataset.round_key(rec)],
        })

    for members in member_lists:
        if len(members) < min_named_rounds:
            for idx in members:
                rec = setup_rounds[idx]
                gm = game_meta.get(str(rec["game_id"]), {})
                unclustered_rounds.append(_round_ref(rec, gm, precision_by_round[idx],
                                                     plant_sites[idx]))
            continue

        med = members[0]
        medoid_idx = med
        if len(members) > 1:
            best_med, best_score = members[0], -1.0
            for m in members:
                score = 0.0
                for o in members:
                    if m == o:
                        score += 1.0
                    else:
                        score += similarity(items_by_round[m], items_by_round[o],
                                           tol_u, tol_v)["similarity"]
                if score > best_score + 1e-12:
                    best_med, best_score = m, score
            medoid_idx = best_med

        name = f"Setup {chr(ord('A') + named_count)}" if named_count < 26 else f"Setup #{named_count + 1}"
        named_count += 1
        n = len(members)

        sims = {}
        for idx in members:
            sims[idx] = 1.0 if idx == medoid_idx else similarity(
                items_by_round[idx], items_by_round[medoid_idx], tol_u, tol_v)["similarity"]

        member_items = [items_by_round[idx] for idx in members]
        items = _aggregate_items(member_items, items_by_round[medoid_idx], tol_u, tol_v, uv)
        centroid_u = (sum(it["u"] * it["share"] for it in items) / sum(it["share"] for it in items)
                      if items and sum(it["share"] for it in items) > 0 else None)
        centroid_v = (sum(it["v"] * it["share"] for it in items) / sum(it["share"] for it in items)
                      if items and sum(it["share"] for it in items) > 0 else None)

        site_mix: dict[str, int] = collections.Counter()
        for idx in members:
            if plant_sites[idx]:
                site_mix[plant_sites[idx]] += 1
        if site_mix:
            site = max(sorted(site_mix), key=lambda s: site_mix[s])
        else:
            site = dataset.nearest_site(calibration, map_name, centroid_u, centroid_v)

        # series spread & opponents
        series_rows: dict[str, dict] = {}
        for idx in members:
            rec = setup_rounds[idx]
            sid = str(rec["series_id"])
            gm = game_meta.get(str(rec["game_id"]), {})
            if sid not in series_rows:
                opponent = None
                for tid, team in (rec.get("teams") or {}).items():
                    if str(tid) != str(team_id):
                        opponent = team.get("name")
                series_rows[sid] = {
                    "series_id": sid, "event": gm.get("event"),
                    "date": (rec.get("started_at") or "")[:10],
                    "opponent": opponent, "n": 0,
                }
            series_rows[sid]["n"] += 1
        series_list = sorted(series_rows.values(), key=lambda s: (s["date"], s["series_id"]))

        rounds_out = []
        for idx in sorted(members, key=lambda i: dataset.round_order(setup_rounds[i])):
            rec = setup_rounds[idx]
            gm = game_meta.get(str(rec["game_id"]), {})
            rounds_out.append(_round_ref(rec, gm, precision_by_round[idx], plant_sites[idx],
                                         similarity_to_medoid=sims[idx]))

        member_set = set(members)
        observations = [{**tpl, "hit": idx in member_set}
                        for idx, tpl in enumerate(obs_template)]
        conf = confidence.assess(observations)

        group["clusters"].append({
            "name": name,
            "label": _label_for(items, site),
            "n": n,
            "frequency": round(n / setup_n, 4),
            "round_share": round(n / defense_n, 4) if defense_n else 0.0,
            "series_spread": len(series_list),
            "series": series_list,
            "site": site,
            "site_mix": dict(sorted(site_mix.items())),
            "centroid_uv": [round(centroid_u, 4) if centroid_u is not None else None,
                            round(centroid_v, 4) if centroid_v is not None else None],
            "items": items,
            "medoid": _round_ref(setup_rounds[medoid_idx],
                                 game_meta.get(str(setup_rounds[medoid_idx]["game_id"]), {}),
                                 precision_by_round[medoid_idx], plant_sites[medoid_idx]),
            "rounds": rounds_out,
            "confidence": conf,
        })

    group["clusters"].sort(key=lambda c: (-c["n"], c["medoid"]["series_id"],
                                          c["medoid"]["game_id"], c["medoid"]["round"]))
    # re-letter after the final sort so A is always the most frequent setup
    for i, cluster in enumerate(group["clusters"]):
        cluster["name"] = f"Setup {chr(ord('A') + i)}" if i < 26 else f"Setup #{i + 1}"
    group["unclustered"] = {
        "n": len(unclustered_rounds),
        "share_of_setup_rounds": round(len(unclustered_rounds) / setup_n, 4),
        "rounds": unclustered_rounds,
    }
    named_rounds = sum(c["n"] for c in group["clusters"])
    group["named_rounds"] = named_rounds
    group["named_share_of_setup_rounds"] = round(named_rounds / setup_n, 4)
    return group


# ------------------------------------------------------------------- playbook
def build_playbook(rounds: list[dict] | None = None, casts: list[dict] | None = None,
                   calibration: dict | None = None, index: dict | None = None,
                   derive_dir=None, team_ids: list[str] | None = None,
                   maps: list[str] | None = None,
                   min_named_rounds: int = MIN_NAMED_ROUNDS,
                   threshold: float = SIM_THRESHOLD) -> dict:
    """Build the full Playbook (or a filtered slice) from derived artifacts."""
    rounds = rounds if rounds is not None else dataset.load_rounds(derive_dir)
    casts = casts if casts is not None else dataset.load_casts(derive_dir)
    calibration = calibration if calibration is not None else dataset.load_calibration(derive_dir)
    index = index if index is not None else dataset.load_index(derive_dir)

    index_games = dataset.game_meta(index)

    casts_by_round: dict[tuple, list[dict]] = collections.defaultdict(list)
    for c in casts:
        casts_by_round[dataset.round_key(c)].append(c)

    team_names: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    by_team_map: dict[tuple[str, str], list[dict]] = collections.defaultdict(list)
    for rec in rounds:
        teams = rec.get("teams") or {}
        defender_ids = [str(tid) for tid, t in teams.items() if t.get("side") == "defender"]
        for tid, t in teams.items():
            team_names[str(tid)][t.get("name") or str(tid)] += 1
        if len(defender_ids) != 1:
            continue
        tid = defender_ids[0]
        if team_ids is not None and tid not in {str(t) for t in team_ids}:
            continue
        if maps is not None and rec.get("map") not in maps:
            continue
        by_team_map[(tid, rec.get("map"))].append(rec)

    teams_out: dict[str, dict] = {}
    for (tid, map_name), group_rounds in by_team_map.items():
        group_rounds.sort(key=dataset.round_order)
        name = team_names[tid].most_common(1)[0][0] if team_names.get(tid) else tid
        group = build_group(tid, name, map_name, group_rounds, casts_by_round,
                            calibration, index_games,
                            min_named_rounds=min_named_rounds, threshold=threshold)
        teams_out.setdefault(tid, {"team_id": tid, "name": name, "maps": {}})
        teams_out[tid]["maps"][map_name] = group

    ordered_teams = {}
    for tid in sorted(teams_out, key=lambda t: (teams_out[t]["name"].lower(), t)):
        team = teams_out[tid]
        team["maps"] = {m: team["maps"][m] for m in sorted(team["maps"])}
        ordered_teams[tid] = team

    total_groups = len(by_team_map)
    named = sum(len(g["clusters"]) for t in ordered_teams.values() for g in t["maps"].values())
    recurring = sum(1 for t in ordered_teams.values() for g in t["maps"].values()
                    for c in g["clusters"] if c["n"] >= 3)
    real_habits = sum(1 for t in ordered_teams.values() for g in t["maps"].values()
                      for c in g["clusters"] if c["confidence"]["verdict"] == "real_habit")
    summary = {
        "teams": len(ordered_teams),
        "team_maps": total_groups,
        "named_clusters": named,
        "clusters_n_ge_3": recurring,
        "real_habit_clusters": real_habits,
        "defense_rounds": sum(g["defense_rounds"] for t in ordered_teams.values()
                              for g in t["maps"].values()),
        "rounds_with_setup": sum(g["rounds_with_setup"] for t in ordered_teams.values()
                                 for g in t["maps"].values()),
        "named_rounds": sum(g["named_rounds"] for t in ordered_teams.values()
                            for g in t["maps"].values()),
    }
    return {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "method": {
            "name": "tolerant-jaccard-leader-medoid",
            "window_s": common.SETUP_WINDOW_S,
            "tolerance_cm": TOLERANCE_CM,
            "similarity_threshold": threshold,
            "role_weight": ROLE_WEIGHT,
            "min_named_rounds": min_named_rounds,
            "utility_match": "same ability + placed/thrown kind within UV tolerance",
            "order": "chronological (started_ts, series_id, game_number, round)",
            "frequency_denominator": "defence rounds with >=1 setup cast (rounds_with_setup)",
            "confidence": "pipeline.confidence.assess over the same rounds_with_setup",
        },
        "teams": ordered_teams,
        "summary": summary,
    }


def get_group(playbook: dict, team: str, map_name: str) -> dict | None:
    """Look a (team_id or team_name, map) group up in a playbook dict."""
    for tid, team_obj in (playbook.get("teams") or {}).items():
        if str(team) not in (str(tid), str(team_obj.get("name"))):
            continue
        if map_name in team_obj.get("maps", {}):
            return team_obj["maps"][map_name]
    return None


def _print_group(group: dict) -> None:
    print(f"# {group['team_name']} on {group['map']} — defence rounds "
          f"{group['defense_rounds']}, with setup {group['rounds_with_setup']} "
          f"({group['named_rounds']} clustered in {len(group['clusters'])} named setups)")
    for c in group["clusters"]:
        conf = c["confidence"]
        lo, hi = conf["wilson95"]
        print(f"  {c['name']:8s} n={c['n']:3d} freq={c['frequency']*100:5.1f}%  "
              f"CI {lo*100:3.0f}-{hi*100:3.0f}%  series={c['series_spread']}  "
              f"[{conf['verdict']}]  {c['label']}")
    print(f"  unclustered singletons: {group['unclustered']['n']}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Build the GHOSTLINE defensive Playbook")
    ap.add_argument("--out", default=None, help="output JSON (default <derive>/playbook.json)")
    ap.add_argument("--team", action="append", default=None, help="team id or name filter")
    ap.add_argument("--map", dest="maps", action="append", default=None, help="map filter")
    ap.add_argument("--print", dest="do_print", action="store_true", help="print a summary table")
    ap.add_argument("--min-named-rounds", type=int, default=MIN_NAMED_ROUNDS)
    ap.add_argument("--threshold", type=float, default=SIM_THRESHOLD)
    args = ap.parse_args(argv)

    team_filter = args.team
    if team_filter:
        # allow team names by resolving against the index of rounds
        rounds = dataset.load_rounds()
        known = {}
        for rec in rounds:
            for tid, t in (rec.get("teams") or {}).items():
                known.setdefault(str(tid), t.get("name"))
        resolved = []
        for token in team_filter:
            if token in known:
                resolved.append(token)
            else:
                resolved.extend([tid for tid, name in known.items() if name == token])
        team_filter = resolved

    playbook = build_playbook(team_ids=team_filter, maps=args.maps,
                              min_named_rounds=args.min_named_rounds,
                              threshold=args.threshold)
    out = args.out or str(common.derive_dir() / "playbook.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(playbook, fh, ensure_ascii=False, separators=(",", ":"))
    print("summary:", json.dumps(playbook["summary"]))
    print("wrote", out)
    if args.do_print:
        for team in playbook["teams"].values():
            for group in team["maps"].values():
                _print_group(group)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
