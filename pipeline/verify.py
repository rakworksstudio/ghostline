"""Compare reconstructed games/rounds against ``meta/games.csv`` ground truth.

Checks per valid series and game:

* every meta game is reconstructed (same game_id, map name, game number);
* reconstructed round count equals ``team1_score + team2_score``;
* round wins per team equal the two scores;
* the last round's winner is ``winner_team_id``.

Issues are returned as data (no printing from worker processes).
"""
from __future__ import annotations

import collections
from typing import Any


def verify_series(meta_games: list[dict[str, Any]], result: dict[str, Any]) -> dict[str, Any]:
    """Return ``{'series_id', 'games_checked', 'issues', 'counts'}``."""
    issues: list[dict[str, Any]] = []
    sid = result["series_id"]
    games_by_id = {g["game_id"]: g for g in result["games"]}
    rounds_by_game: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    for r in result["rounds"]:
        rounds_by_game[r["game_id"]].append(r)

    meta_ids = set()
    for mg in meta_games:
        gid = mg["game_id"]
        meta_ids.add(gid)
        recon = games_by_id.get(gid)
        if recon is None:
            issues.append({"series_id": sid, "game_id": gid, "game_number": mg.get("game_number"),
                           "kind": "missing_game", "detail": "game not reconstructed from feed"})
            continue
        if (recon.get("map") or "").lower() != (mg.get("map") or "").lower():
            issues.append({"series_id": sid, "game_id": gid, "game_number": mg.get("game_number"),
                           "kind": "map_mismatch", "detail": f"meta={mg.get('map')} recon={recon.get('map')}"})
        if recon.get("game_number") != mg.get("game_number"):
            issues.append({"series_id": sid, "game_id": gid, "game_number": mg.get("game_number"),
                           "kind": "game_number_mismatch",
                           "detail": f"meta={mg.get('game_number')} recon={recon.get('game_number')}"})

        rlist = rounds_by_game.get(gid, [])
        expected = int(mg["team1_score"]) + int(mg["team2_score"])
        if len(rlist) != expected:
            issues.append({"series_id": sid, "game_id": gid, "game_number": mg.get("game_number"),
                           "kind": "round_count_mismatch",
                           "detail": f"meta_score={mg['team1_score']}-{mg['team2_score']} expected={expected} recon={len(rlist)}"})

        wins: collections.Counter[str] = collections.Counter()
        for r in rlist:
            if r.get("winner_team_id"):
                wins[r["winner_team_id"]] += 1
        for tid_key, score_key in (("team1_id", "team1_score"), ("team2_id", "team2_score")):
            if wins.get(mg[tid_key], 0) != int(mg[score_key]):
                issues.append({"series_id": sid, "game_id": gid, "game_number": mg.get("game_number"),
                               "kind": "round_wins_mismatch",
                               "detail": f"team {mg[tid_key]} meta_score={mg[score_key]} recon_wins={wins.get(mg[tid_key], 0)}"})
        last_winner = rlist[-1].get("winner_team_id") if rlist else None
        if rlist and last_winner != mg["winner_team_id"]:
            issues.append({"series_id": sid, "game_id": gid, "game_number": mg.get("game_number"),
                           "kind": "winner_mismatch",
                           "detail": f"meta_winner={mg['winner_team_id']} recon_last_winner={last_winner}"})

        missing_action = sum(1 for r in rlist if not r.get("action_start_ts"))
        missing_winner = sum(1 for r in rlist if not r.get("winner_team_id"))
        if missing_action:
            issues.append({"series_id": sid, "game_id": gid, "game_number": mg.get("game_number"),
                           "kind": "round_missing_action_start", "detail": f"{missing_action} rounds"})
        if missing_winner:
            issues.append({"series_id": sid, "game_id": gid, "game_number": mg.get("game_number"),
                           "kind": "round_missing_winner", "detail": f"{missing_winner} rounds"})

    for gid, recon in games_by_id.items():
        if gid not in meta_ids:
            issues.append({"series_id": sid, "game_id": gid, "game_number": recon.get("game_number"),
                           "kind": "extra_game", "detail": "game reconstructed but absent from meta/games.csv"})

    return {
        "series_id": sid,
        "games_checked": len(meta_games),
        "rounds_reconstructed": len(result["rounds"]),
        "issues": issues,
        "counts": dict(collections.Counter(i["kind"] for i in issues)),
    }
