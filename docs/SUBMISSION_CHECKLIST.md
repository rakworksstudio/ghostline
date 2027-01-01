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

- [ ] **Code repository** — public GitHub repo; root `LICENSE` (MIT) visible in the About section; all source, assets, run instructions; `.junie/` committed as evidence.
- [ ] **Working project** — live demo URL (GitHub Pages), free and unrestricted for judges until judging ends 2027-02-03 15:00 PST (2027-02-04 08:00 KST).
- [ ] **Text description** — features + which JetBrains tools were used and what each did (English).
- [ ] **Methodology write-up** — approach + how GHOSTLINE solves Category 1's problem (English).
- [ ] **Demo video** — ≤3:00, public on YouTube, shows the project working on the device it was built for; no third-party trademarks, no copyrighted music (English narration/captions).
- [ ] **Category** — Category 1 (VAL/GC): VALORANT Tactical Scouting, Utility Placement & Operator Profiler.
- [ ] **Bonus (optional)** — direct URL to `AI_SHOWCASE.md` in the public repo (Bonus: Best AI-Powered Workflow Story).

## Category 1 quality bar (what judges look for)

- [ ] At least one useful, data-backed tactical insight for Cloud9, with supporting evidence (sample size, rounds/matches analysed).
- [ ] Coach-friendly visualizations: heatmaps with gradients or hard numbers ("75/100 rounds"), filters (opponent, map, player, agent, comp, patch, side, weapon, ability).
- [ ] Every tendency shows its evidence (n rounds, series count, frequency, interval, stability).
- [ ] Anti-strat output: data-backed ways Cloud9 could respond.
- [ ] Self-scouting: Cloud9 / Cloud9 GC own tendencies.
- [ ] Not a chat-bot prompt format — visual insight tool.

## Repo hygiene before push

- [ ] `scripts/check_no_data_leak.sh` prints nothing.
- [ ] `git ls-files | grep -Ei '\.(zst|jsonl|parquet|sqlite|duckdb)$|stl-hackathon|series\.csv|^meta/'` → empty.
- [ ] `web/public/packs/` contains aggregates only (reviewed file by file).
- [ ] README has: live demo URL, video URL, judge quick start, JetBrains tooling, data license note, license.
- [ ] Repo About: description + MIT license detected + demo URL.
- [ ] No secrets, no personal data beyond public handles.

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
