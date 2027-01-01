# web/ — GHOSTLINE app (Vite + React + TypeScript)

Scaffold placeholder. To be created on Day 6 (`PLAN.md §4.3`). Static build → GitHub Pages (fallback: Vercel / Cloudflare Pages). Reads `public/packs/*.json` (aggregates only).

## Screens (spec)

| Route | Purpose | Must show |
|---|---|---|
| `/` | Pick opponent + map | opponent cards with data window (series, games, patch), sample sizes; "Self-Scout" entry for Cloud9 / Cloud9 GC |
| `/playbook/:team/:map` | Opponent defensive playbook | setup cards: frequency, `n` rounds/series, Wilson CI, split-half badge, fluke flag, precision badge, mini-map thumbnail; sort by frequency/stability |
| `/ghost/:team/:map/:setup` | Ghost Round | map with the setup drawn as it appears after freeze time; timeline scrub 0–25 s; player standing spots; toggle pieces (trip/bot/wall/info); "show evidence rounds" drawer |
| `/counter/:team/:map` | Counter-Strat Compiler | site exposure index, gap map (least-covered entry), clear spots list, "Download Scout Card" (print CSS → PDF) |
| `/selfscout` | Cloud9 / Cloud9 GC mirror | same playbook view applied to our own rounds, "predictable" alerts |

## Rules for UI copy

- English only (judges). No jargon without a number next to it.
- Every statistic carries `n=…`; estimates are labelled "est." with an uncertainty ring.
- No Riot/Cloud9/JetBrains logos beyond factual text mentions; original visual identity.
- Empty/error states are designed, not afterthoughts.
