# Junie playbook — GHOSTLINE

Read `AGENTS.md` first. This file lists how we want Junie to work in this repo.

## Ground truth

- Plan, rubric mapping, timeline: `PLAN.md`.
- Data facts and traps: `AGENTS.md` → "Data contract", `docs/DATA_NOTES.md`.
- Data lives OUTSIDE the repo: `STL_DATA_DIR` (default `../stl-hackathon-2026-grid-starter`). Never commit it.

## Definition of done for any pipeline change

1. `pytest -q` green.
2. `STL_DATA_DIR=../stl-hackathon-2026-grid-starter python pipeline/probe_rounds.py 2972936` still runs and its JSON keeps the same keys.
3. `scripts/check_no_data_leak.sh` prints nothing.
4. New numbers shown to judges have an `n=` and are reproducible from `pipeline/` output only.

## Definition of done for any UI change

1. Runs with `npm run build` without warnings that affect behaviour.
2. Screenshot of the changed screen taken and inspected (empty state, normal state, small width).
3. Every statistic on screen shows its sample size; estimates are labelled.

## Preferred commands

- `/verify-data` — run the data integrity checks against `meta/games.csv` (round counts, winners, map names).
- `/build-pack` — rebuild `web/public/packs/` from `STL_DATA_DIR` and print a summary table.

## Style

- TypeScript strict; React function components; no heavy chart libraries (SVG/Canvas hand-rolled for the map).
- Python 3.12, stdlib + `zstandard` + `numpy` only unless a new dependency is justified in the PR/commit message.
- Commit messages: `feat(pipeline): …`, `fix(web): …`, `docs: …`; reference the Junie session when Junie wrote the change.
