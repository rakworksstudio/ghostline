# Submission checklist — Sky's The Limit 2026 (Category 1 + Bonus)

Deadline: **2027-01-12 11:00 PST = 2027-01-13 04:00 KST**. Internal freeze 2027-01-12 18:00 KST; submit by 22:00 KST.
Source: `cloud9.devpost.com` (Requirements, `/rules`, `/details/submission-specifics`), checked 2027-01-01.

## Eligibility

- [ ] Entrant: adult resident of Korea (allowed; not on the excluded list).
- [ ] Original work, owned by entrant; no third-party rights violation.
- [ ] Built with at least one JetBrains tool → **Junie CLI (Junie Lite)** used and documented.
- [ ] GRID data used only for this hackathon project; no redistribution.
- [ ] Riot Games developer policy compliance; no Riot content recreated.

## Required submission items (Devpost form)

- [x] **Code repository** — public GitHub repo **https://github.com/rakworksstudio/ghostline** (pushed 2027-01-01); root `LICENSE` (MIT); all source, assets, run instructions; `.junie/` and `.junie-logs/` committed as evidence.
- [x] **Working project** — live demo **https://ghostline-c94.pages.dev/** (Cloudflare Pages, free, no login), live Playwright QA 0 errors; keep it up through 2027-02-04 08:00 KST.
- [x] **Text description** (draft) — `DEVPOST_DRAFT.md` (features + JetBrains tool and what it did, English).
- [x] **Methodology write-up** (draft) — `DEVPOST_DRAFT.md` §3.
- [x] **Demo video** — public on YouTube **https://youtu.be/uOT21a5UIuE** (2:45.5, 1080p30, English narration + burned-in captions, recorded from the live site; re-recorded 2027-01-01 after the PATCH DRIFT `[object Object]` fix — the earlier upload `dsxNYLwlRRw` is now Unlisted); master file `downloads/ghostline-demo-en.mp4` (46.1 MB, H.264/AAC).
- [x] **Category** — Category 1 (VAL/GC): VALORANT Tactical Scouting, Utility Placement & Operator Profiler.
- [x] **Bonus (optional)** — direct URL https://github.com/rakworksstudio/ghostline/blob/main/AI_SHOWCASE.md (Bonus: Best AI-Powered Workflow Story).

## Category 1 quality bar (what judges look for)

- [ ] At least one useful, data-backed tactical insight for Cloud9, with supporting evidence (sample size, rounds/matches analysed).
- [ ] Coach-friendly visualizations: heatmaps with gradients or hard numbers ("75/100 rounds"), filters (opponent, map, player, agent, comp, patch, side, weapon, ability).
- [ ] Every tendency shows its evidence (n rounds, series count, frequency, interval, stability).
- [ ] Anti-strat output: data-backed ways Cloud9 could respond.
- [ ] Self-scouting: Cloud9 / Cloud9 GC own tendencies.
- [ ] Not a chat-bot prompt format — visual insight tool.

## Repo hygiene before push

- [x] `scripts/check_no_data_leak.sh` prints nothing (working tree + git history scanned 2027-01-01).
- [x] `git ls-files | grep -Ei '\.(zst|jsonl|parquet|sqlite|duckdb)$|stl-hackathon|series\.csv|^meta/'` → empty.
- [x] `web/public/packs/` contains aggregates only (validated by `emit.validate_aggregate` / `emit.find_ghost_violations` in tests).
- [x] README has live demo URL, judge quick start, screenshots, JetBrains tooling, data license note, license — demo video URL line now points to https://youtu.be/uOT21a5UIuE.
- [x] Repo About: description + **MIT License** detected + homepage `https://ghostline-c94.pages.dev/` + topics (valorant, tactical-scouting, jetbrains-junie, hackathon, react, python).
- [x] No secrets, no personal data beyond public handles (secret scan over working tree + 769 git objects: 0 hits; personal e-mail removed from history).

## Timing & approvals

- [ ] A. JetBrains account login (before Day 1 build) — user sign-in via browser.
- [ ] B. Devpost "Join Hackathon" (by Day 10) — user login (Google).
- [ ] C. GitHub public repo + push (Day 10) — user approval.
- [ ] D. YouTube public upload (Day 9) — user approval.
- [ ] E. Public demo deploy (Day 8) — user approval (GitHub Pages).
- [ ] F. Final Submit (Jan 12, 22:00 KST) — user approval; save confirmation screenshot.

## After submission

- [ ] Keep demo URL and repo unchanged and public through 2027-02-04 08:00 KST.
- [ ] Check Devpost messages/email for judge questions (office hours via Cloud9 Discord optional).
- [ ] Winners ~2027-02-08 12:00 PST (2027-02-09 05:00 KST).
