# Demo video — 3:00 storyboard (≤3:00 hard limit, public YouTube)

Language: English narration + burned-in English captions. No music, no third-party logos/trademarks on screen (Cloud9/JetBrains may be named in speech/text factually). 1080p60 screen capture of the real app + a short Junie CLI terminal shot. Every number shown must exist in the app.

| Time | Visual | Narration (draft) |
|---|---|---|
| 0:00–0:15 | Cold open: a coach's problem in one line on screen — "Where will they trip?"; quick cut of a messy VOD scrub (ours, not game footage: use our own map/app UI only) | "Before every VALORANT match, coaches scrub hours of VOD to find where an opponent hides their trips, bots and walls. Heatmaps show dots. They don't tell you which setup a team actually runs — or how sure you can be." |
| 0:15–0:35 | App home: opponent cards (data window, series/games, n) → pick opponent and map | "This is GHOSTLINE. Pick an opponent and a map. Every number here comes from official GRID match data — round counts and series counts are on every card." |
| 0:35–0:55 | Playbook screen: 3–4 setup cards with frequency bar, n, CI, stability badge, fluke flag | "GHOSTLINE turns their defensive rounds into a playbook: the handful of setups they actually rehearse. Each card shows frequency, sample size, a 95% interval, and whether the habit repeats across matches or is a one-match fluke." |
| 0:55–1:25 | Ghost Round: click top setup → map animates: cast spots appear in time order; scrub timeline; standing spots; piece toggles; evidence drawer opens | "Open a setup and their round plays back as a ghost round: who stands where, which trip or bot goes down, and when — a median of under two seconds after freeze time ends. Scrub the timeline, isolate one piece, or open the evidence drawer to see the exact rounds behind it." |
| 1:25–1:50 | Counter screen: site exposure, gap map glow on least-covered entry, clear spots, scout card export | "Then compile the counter. Site exposure tells you which site is thin. The gap map shows the entry their setup covers least. Clear spots list what breaks their top setup. Hit export — a one-page scout card for the players, with evidence tags on every claim." |
| 1:50–2:15 | Self-Scout Mirror: Cloud9 GC and Cloud9 rounds | "And we pointed it at ourselves: the same engine runs on Cloud9 and Cloud9 GC, so we can see our own defensive tells before anyone else does." |
| 2:15–2:40 | Terminal: Junie CLI session; `.junie/` folder on screen; commit log | "GHOSTLINE was built end-to-end with Junie — JetBrains' AI coding agent — on its free Junie Lite tier. Project rules, a custom GRID data skill and slash commands live in dot-junie and are committed with every session trace, including the data bug Junie helped catch." |
| 2:40–3:00 | End card: repo URL, demo URL, "Data: GRID / Cloud9 × JetBrains Sky's The Limit 2026" | "The demo is live and the pipeline is reproducible from the official GRID data. Play their setup before they do. Thanks for watching." |

## Production checklist

- [ ] Record at 1920×1080, 60 fps; cursor highlights on; zoom crops for numbers.
- [ ] Verify every on-screen number matches `web/public/packs/` output (no mock numbers).
- [ ] No copyrighted music; optional soft UI clicks only (self-recorded) or silence.
- [ ] Burned-in captions + auto captions checked for English name spelling (VALORANT, GRID, Junie, Cloud9).
- [ ] Runtime ≤ 2:55 to be safe.
- [ ] Upload as Public; title: `GHOSTLINE — Play their setup before they do (Cloud9 × JetBrains Sky's The Limit 2026)`; description includes repo + demo links + data/license note ("GRID data not redistributed; aggregates only").
- [ ] Confirm the link works logged-out (incognito check).
