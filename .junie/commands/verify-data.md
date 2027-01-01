Run the GHOSTLINE data integrity checks against the GRID starter repo at `$STL_DATA_DIR` (default `../stl-hackathon-2026-grid-starter`) for series `$series` (comma-separated list; default `2972936,2819690`).

Checks to perform and report as a short table:
1. Every game in `meta/games.csv` for those series is reconstructed with the same map name, game number and winner.
2. Rounds reconstructed per game equals the score sum (plus overtime rounds) — flag any mismatch.
3. Defender setup casts (see `pipeline/probe_rounds.py`, `SETUP_UTIL`, 0 <= t <= 25 s) per map, with median cast time.
4. Series with `session_valid=false` are listed and excluded from results.
5. `scripts/check_no_data_leak.sh` prints nothing.

Do not modify data files. If something fails, show the exact rows and propose a code fix in `pipeline/`.
