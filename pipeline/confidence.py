"""Day 4 — Confidence Engine: is a pattern a real habit or noise?

Every metric (setup frequency, site tendency, attacker win rate, ...) is passed
in as a list of per-round observations and gets the same honest treatment:

* sample size ``n`` and hits ``k`` with a Wilson 95% interval;
* **split-half stability** — does the pattern repeat in the first and second
  half of the rounds (chronological order)?
* **single-match concentration** — does one series carry the pattern?
* **tracking precision weighting** — 1 Hz (VCT Americas 2025) vs 5 Hz
  (Game Changers NA 2026) rounds are weighted differently and the effective
  sample size is reported;
* **patch drift** — does the share change between earlier and later patches?

The output ends with a verdict: ``real_habit``, ``likely_habit``, ``mixed``,
``noise`` or ``no_data`` and a one-line English answer.

Pure standard library, deterministic (no randomness, no clock in the result).
"""
from __future__ import annotations

import math
from typing import Any, Iterable

Z95 = 1.959963984540054

#: How much a round counts in the weighted estimate by tracking precision.
#: 5 Hz interpolated samples bracket a cast within ~100 ms, 1 Hz within ~500 ms,
#: so a low-precision round gets half the weight of a high-precision one.
PRECISION_WEIGHT: dict[str, float] = {
    "high-5hz": 1.0,
    "low-1hz": 0.5,
    "unknown": 0.25,
}

#: Thresholds are exported so tests and UI copy can quote the same numbers.
MIN_SPLIT_N = 6              # need at least 3 rounds per half
NOISE_MAX_N = 4              # below this: not enough evidence
NOISE_MAX_CI_HALF = 0.30     # Wilson 95% half-width above 30%p -> noise
MIN_WILSON_LOW = 0.02        # Wilson lower bound below 2% -> indistinguishable from noise
HABIT_MIN_N = 10
HABIT_MAX_CI_HALF = 0.22
HABIT_MIN_SHARE = 0.12       # a "real habit" must cover at least 12% of the rounds
CONCENTRATION_TOP_SHARE = 0.60  # one series supplies >= 60% of the hits -> warn
STABLE_RATIO = 0.50             # min(share_first, share_second)/max >= 0.5
DRIFT_MIN_PATCH_N = 4           # per patch group (earlier vs later)
DRIFT_Z = 1.96
DRIFT_MIN_DIFF = 0.15


# ------------------------------------------------------------------ statistics
def wilson_interval(k: int, n: int, z: float = Z95) -> tuple[float, float]:
    """Wilson score interval for ``k`` hits out of ``n`` trials (95% by default)."""
    if n <= 0:
        return 0.0, 1.0
    k = max(0, min(n, k))
    p = k / n
    z2 = z * z
    denom = 1.0 + z2 / n
    centre = (p + z2 / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z2 / (4.0 * n)) / n)) / denom
    low, high = centre - half, centre + half
    # clamp floating-point noise at the exact boundaries (k == 0 -> 0.0, k == n -> 1.0)
    if low <= 1e-12:
        low = 0.0
    if high >= 1.0 - 1e-12:
        high = 1.0
    return max(0.0, low), min(1.0, high)


def two_proportion_z(k1: int, n1: int, k2: int, n2: int) -> tuple[float, float]:
    """Two-sided z test of two proportions -> ``(z, p_value)``."""
    if n1 <= 0 or n2 <= 0:
        return 0.0, 1.0
    p1, p2 = k1 / n1, k2 / n2
    pooled = (k1 + k2) / (n1 + n2)
    se = math.sqrt(max(0.0, pooled * (1.0 - pooled) * (1.0 / n1 + 1.0 / n2)))
    if se == 0.0:
        return 0.0, 1.0
    z = (p1 - p2) / se
    p_value = math.erfc(abs(z) / math.sqrt(2.0))
    return z, p_value


def effective_sample_size(weights: Iterable[float]) -> float:
    """Kish effective sample size ``(sum w)^2 / sum w^2``."""
    ws = list(weights)
    total = sum(ws)
    squares = sum(w * w for w in ws)
    if squares <= 0:
        return 0.0
    return (total * total) / squares


def _parse_patch(patch: str | None) -> tuple[int, ...]:
    if not patch:
        return (0,)
    parts = []
    for part in str(patch).split("."):
        try:
            parts.append(int(part))
        except ValueError:
            parts.append(0)
    return tuple(parts) or (0,)


def _precision_weight(precision: str | None) -> float:
    return PRECISION_WEIGHT.get(precision or "unknown", PRECISION_WEIGHT["unknown"])


# ------------------------------------------------------------------ assessment
def assess(observations: list[dict]) -> dict[str, Any]:
    """Assess one binary per-round metric.

    Each observation is a dict with:

    * ``hit`` (bool) — the round showed the pattern;
    * ``series_id`` (str) — for concentration checks;
    * ``game_id`` (str, optional) — for the single-game share;
    * ``patch`` (str, optional), e.g. ``"10.07"`` — for drift checks;
    * ``precision`` (str, optional) — ``"high-5hz"`` / ``"low-1hz"`` / ``"unknown"``;
    * ``order`` (number, optional) — chronological key; sorted ascending if
      **every** observation carries one, otherwise the given order is kept.
    """
    obs = [dict(o) for o in observations]
    if obs and all(o.get("order") is not None for o in obs):
        obs.sort(key=lambda o: o["order"])

    n = len(obs)
    hits = sum(1 for o in obs if o.get("hit"))
    if n == 0:
        return {
            "n": 0, "hits": 0, "share": None,
            "wilson95": [0.0, 1.0], "ci_half_width": 1.0,
            "effective_n": 0.0, "precision_weighted_share": None,
            "split_half": {"status": "insufficient", "n_first": 0, "n_second": 0,
                           "share_first": None, "share_second": None,
                           "ratio": None, "reproduced": False},
            "concentration": {"distinct_series": 0, "distinct_games": 0,
                              "top_series_id": None, "top_series_hits": 0,
                              "top_series_share": 0.0, "top_game_share": 0.0,
                              "max_single_series_share": 0.0,
                              "leave_top_series_out_share": None,
                              "warning": False},
            "precision": {"high_n": 0, "low_n": 0, "unknown_n": 0,
                          "low_share": 0.0, "weighted_share": None,
                          "effective_n": 0.0, "weighted_wilson95": [0.0, 1.0],
                          "warning": False},
            "patch": {"patches": [], "drift": None, "z": None, "p_value": None,
                      "share_early": None, "share_late": None, "n_early": 0,
                      "n_late": 0, "latest_patch": None, "latest_share": None},
            "flags": ["no_data"],
            "verdict": "no_data",
            "is_habit": False,
            "answer": "No data.",
        }

    share = hits / n
    lo, hi = wilson_interval(hits, n)
    ci_half = (hi - lo) / 2.0

    # --- split half: first half vs second half of the chronological rounds ---
    split = {"status": "insufficient", "n_first": 0, "n_second": 0,
             "share_first": None, "share_second": None, "ratio": None,
             "reproduced": False}
    if n >= MIN_SPLIT_N:
        mid = n // 2
        first, second = obs[:mid], obs[mid:]
        n1, n2 = len(first), len(second)
        k1 = sum(1 for o in first if o.get("hit"))
        k2 = sum(1 for o in second if o.get("hit"))
        s1 = k1 / n1 if n1 else None
        s2 = k2 / n2 if n2 else None
        reproduced = bool(k1 > 0 and k2 > 0)
        ratio = None
        if s1 is not None and s2 is not None and max(s1, s2) > 0:
            ratio = min(s1, s2) / max(s1, s2)
        if not reproduced:
            status = "unstable"
        elif ratio is not None and ratio >= STABLE_RATIO:
            status = "stable"
        else:
            status = "partial"
        split = {"status": status, "n_first": n1, "n_second": n2,
                 "share_first": round(s1, 4), "share_second": round(s2, 4),
                 "ratio": round(ratio, 4) if ratio is not None else None,
                 "reproduced": reproduced}

    # --- concentration: does one series (or one game) carry the hits? ---
    per_series: dict[str, dict[str, int]] = {}
    per_game: dict[str, dict[str, int]] = {}
    for o in obs:
        sid = str(o.get("series_id") or "?")
        slot = per_series.setdefault(sid, {"n": 0, "hits": 0})
        slot["n"] += 1
        slot["hits"] += 1 if o.get("hit") else 0
        if o.get("game_id") is not None:
            gid = str(o.get("game_id"))
            gslot = per_game.setdefault(gid, {"n": 0, "hits": 0})
            gslot["n"] += 1
            gslot["hits"] += 1 if o.get("hit") else 0
    if hits > 0:
        top_sid, top = max(per_series.items(),
                           key=lambda kv: (kv[1]["hits"], kv[1]["n"], kv[0]))
        top_hits = top["hits"]
        top_share = top_hits / hits
    else:
        top_sid, top_hits, top_share = None, 0, 0.0
    top_game_share = (max((g["hits"] for g in per_game.values()), default=0) / hits
                      if hits > 0 else 0.0)
    leave_out_share = None
    if top_sid is not None:
        rest = [o for o in obs if str(o.get("series_id") or "?") != top_sid]
        rest_hits = sum(1 for o in rest if o.get("hit"))
        leave_out_share = round(rest_hits / len(rest), 4) if rest else None
    concentration = {
        "distinct_series": len(per_series),
        "distinct_games": len(per_game) if per_game else None,
        "top_series_id": top_sid,
        "top_series_hits": top_hits,
        "top_series_share": round(top_share, 4),
        "top_game_share": round(top_game_share, 4),
        "max_single_series_share": round(top_share, 4),
        "leave_top_series_out_share": leave_out_share,
        "warning": bool(hits > 0 and (len(per_series) < 2 or
                                      top_share >= CONCENTRATION_TOP_SHARE)),
    }

    # --- precision weighting ---
    weights = [_precision_weight(o.get("precision")) for o in obs]
    high_n = sum(1 for o in obs if o.get("precision") == "high-5hz")
    low_n = sum(1 for o in obs if o.get("precision") == "low-1hz")
    unknown_n = n - high_n - low_n
    total_w = sum(weights)
    weighted_hits = sum(w for w, o in zip(weights, obs) if o.get("hit"))
    weighted_share = weighted_hits / total_w if total_w > 0 else None
    n_eff = effective_sample_size(weights)
    if weighted_share is None:
        wlo, whi = 0.0, 1.0
    else:
        wlo, whi = wilson_interval(weighted_share * n_eff, n_eff)
    precision = {
        "high_n": high_n,
        "low_n": low_n,
        "unknown_n": unknown_n,
        "low_share": round(low_n / n, 4),
        "weighted_share": round(weighted_share, 4) if weighted_share is not None else None,
        "effective_n": round(n_eff, 2),
        "weighted_wilson95": [round(wlo, 4), round(whi, 4)],
        "warning": bool(low_n / n > 0.5),
    }

    # --- patch drift ---
    patch_groups: dict[str, dict[str, int]] = {}
    for o in obs:
        p = o.get("patch")
        if p is None:
            continue
        slot = patch_groups.setdefault(str(p), {"n": 0, "hits": 0})
        slot["n"] += 1
        slot["hits"] += 1 if o.get("hit") else 0
    ordered_patches = sorted(patch_groups, key=_parse_patch)
    patch_rows = [{"patch": p, "n": patch_groups[p]["n"], "hits": patch_groups[p]["hits"],
                   "share": round(patch_groups[p]["hits"] / patch_groups[p]["n"], 4)}
                  for p in ordered_patches]
    drift: bool | None = None
    z_val = p_val = None
    early_share = late_share = None
    n_early = n_late = 0
    latest_patch = ordered_patches[-1] if ordered_patches else None
    latest_share = patch_rows[-1]["share"] if patch_rows else None
    # compare the earlier half of the patches against the later half
    if len(ordered_patches) >= 2:
        eligible = [p for p in ordered_patches if patch_groups[p]["n"] >= DRIFT_MIN_PATCH_N]
        if len(eligible) >= 2:
            cut = len(eligible) // 2
            early, late = eligible[:cut], eligible[cut:]
            k_e = sum(patch_groups[p]["hits"] for p in early)
            n_e = sum(patch_groups[p]["n"] for p in early)
            k_l = sum(patch_groups[p]["hits"] for p in late)
            n_l = sum(patch_groups[p]["n"] for p in late)
            if n_e and n_l:
                early_share = round(k_e / n_e, 4)
                late_share = round(k_l / n_l, 4)
                n_early, n_late = n_e, n_l
                z_val, p_val = two_proportion_z(k_l, n_l, k_e, n_e)
                drift = bool(abs(z_val) >= DRIFT_Z and abs(k_l / n_l - k_e / n_e) >= DRIFT_MIN_DIFF)
    patch = {
        "patches": patch_rows,
        "drift": drift,
        "z": round(z_val, 3) if z_val is not None else None,
        "p_value": round(p_val, 4) if p_val is not None else None,
        "share_early": early_share,
        "share_late": late_share,
        "n_early": n_early,
        "n_late": n_late,
        "latest_patch": latest_patch,
        "latest_share": latest_share,
    }

    # --- flags & verdict ---
    flags: list[str] = []
    if n <= NOISE_MAX_N:
        flags.append("small_sample")
    if ci_half > NOISE_MAX_CI_HALF:
        flags.append("wide_ci")
    if concentration["warning"]:
        flags.append("single_match_concentration")
    if split["status"] == "insufficient":
        flags.append("split_half_insufficient")
    elif split["status"] == "unstable":
        flags.append("split_half_unstable")
    elif split["status"] == "partial":
        flags.append("split_half_partial")
    if hits > 0 and lo < MIN_WILSON_LOW:
        flags.append("rare_share")
    if precision["warning"]:
        flags.append("low_precision_dominant")
    if drift is True:
        flags.append("patch_drift")
    elif drift is None:
        flags.append("patch_drift_untested")

    if n <= NOISE_MAX_N or ci_half > NOISE_MAX_CI_HALF or lo < MIN_WILSON_LOW:
        verdict = "noise"
    elif concentration["warning"] or split["status"] == "unstable" or drift is True:
        verdict = "mixed"
    elif (n >= HABIT_MIN_N and ci_half <= HABIT_MAX_CI_HALF
          and share >= HABIT_MIN_SHARE
          and split["status"] in ("stable", "partial")):
        verdict = "real_habit"
    else:
        verdict = "likely_habit"

    answer = _answer(n, hits, share, lo, hi, verdict, split, concentration,
                     precision, drift)

    return {
        "n": n,
        "hits": hits,
        "share": round(share, 4),
        "wilson95": [round(lo, 4), round(hi, 4)],
        "ci_half_width": round(ci_half, 4),
        "effective_n": round(n_eff, 2),
        "precision_weighted_share": precision["weighted_share"],
        "split_half": split,
        "concentration": concentration,
        "precision": precision,
        "patch": patch,
        "flags": flags,
        "verdict": verdict,
        "is_habit": verdict in ("real_habit", "likely_habit"),
        "answer": answer,
    }


def _pct(value: float | None) -> str:
    return "–" if value is None else f"{value * 100:.0f}%"


def _answer(n: int, hits: int, share: float, lo: float, hi: float, verdict: str,
            split: dict, concentration: dict, precision: dict,
            drift: bool | None) -> str:
    core = (f"{hits}/{n} rounds ({share * 100:.0f}%, 95% CI "
            f"{lo * 100:.0f}–{hi * 100:.0f}%)")
    if verdict == "noise":
        if n <= NOISE_MAX_N:
            return f"Noise risk: only {n} rounds — {core}."
        if lo < MIN_WILSON_LOW:
            return f"Noise risk: too rare to separate from noise — {core}."
        return f"Noise risk: interval too wide to trust — {core}."
    if concentration["warning"]:
        return (f"Mixed: {core}, but {concentration['top_series_hits']} of "
                f"{hits} hits come from one series ({concentration['top_series_id']}).")
    if split["status"] == "unstable":
        return f"Mixed: {core}, but it disappears in one half of the rounds."
    if drift is True:
        return (f"Mixed: {core}, and the share drifted across patches "
                f"({_pct(split['share_first'])} → {_pct(split['share_second'])} in split-half).")
    extra = []
    if split["status"] in ("stable", "partial"):
        extra.append(f"split-half {_pct(split['share_first'])} vs {_pct(split['share_second'])}")
    if precision["warning"]:
        extra.append(f"low-precision tracking ({_pct(precision['low_share'])} 1 Hz)")
    tail = f" — {'; '.join(extra)}" if extra else ""
    label = "Real habit" if verdict == "real_habit" else "Likely habit"
    return f"{label}: {core}{tail}."
