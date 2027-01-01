# GHOSTLINE — verified app screenshots (2027-01-01)

Real Playwright captures of the production build (`web/dist`, `npm run build` → `tsc --noEmit && vite build`) served statically. Captured at **1440×900** (desktop) and **390×844** (mobile, 2× DPR). QA run on the final build: zero console errors, zero page errors, zero HTTP 404s on all real routes, zero horizontal document overflow; the only 404 observed in QA is the intentional missing-route check (`#/playbook/nope/nope` → designed "No Scout Card at this route" state).

| # | File | Route | What to look at |
|---|---|---|---|
| 01 | `01-landing-hero-1440x900.png` | `#/` | Headline, live pool numbers, featured Scout Card (Cloud9 GC · Lotus Setup A, `real_habit` 22 %, CI 14–33 %) with the schematic map + Wilson 95 % whisker. |
| 02 | `02-landing-coverage-1440x900.png` | `#/` (scrolled) | Filter chips, team rail (`Cloud9 GC` / `Cloud9` / `Sentinels` featured first, real-habit counts, `MIRROR` tags), Cloud9 GC map-coverage cards with schematic thumbnails and cast-order markers. |
| 03 | `03-playbook-cloud9gc-lotus-1440x900.png` | `#/playbook/cloud9-gc/lotus` | Scope chips, KPI strip, Setup A card: frequency bar + Wilson whisker (axis 0–100 %), cast-order mini map, utility chips with mean cast time, flags, confidence answer. |
| 04 | `04-ghost-round-cloud9gc-lotus-setup-a-1440x900.png` | `#/ghost/cloud9-gc/lotus/Setup A` | Ghost Round mid-play at **T+ 02.43 s**: both casts drawn with facing/launch arrows, labels, plant marker, round-start standing pips, round selector, 5 Hz tracking badge, cast log, scrubber with cast pins, legend overlay. |
| 05 | `05-counter-gapmap-1440x900.png` | `#/counter/sentinels/lotus` | 32×32 **Gap Map** (gap layer) on the schematic footprint: lane badges 1–5, dashed spawn→plant corridor estimates, active-lane callout pinned to the empty top-left corner inside the map frame (never overlaps a lane badge: verified 0 px² overlap for all 5 lanes at 1440×900 and 390×844), top uncovered lanes panel (`gap 100`, coverage 3.8 %, 31 rounds), method + "no wall geometry" honesty note. |
| 05b | `05b-counter-sentinels-lotus-full.png` | same, full page | Full counter-strat page: recommended attack callout (`HIT B SITE`, exposure 74.8/100 thin), site exposure cards, gap map, clear-spots table (`[n=…]`), evidence ledger of every claim, method & sources. |
| 06 | `06-selfscout-1440x900.png` | `#/selfscout` | Predictability alerts + Cloud9 (9 maps) / Cloud9 GC (6 maps) side-by-side mirror with exposed-site chips. |
| 07 | `07-scout-card-sheet.png` | `#/card/sentinels/lotus` | Printable 1-page Scout Card sheet (white "paper" on dark desk). |
| 08 | `08-scout-card-sentinels-lotus.pdf` | same (print CSS) | `window.print()` output via Playwright `page.pdf({ format: 'A4' })` — **1 page**, A4. |
| 09–12 | `09-mobile-*.png` … `12-mobile-*.png` | landing, ghost (mid-play), counter gap map, self-scout | 390×844 layouts: no horizontal overflow, controls reachable, map labels readable. |

Interactive checks recorded in the same QA run: landing team-chip → map cards (Cloud9 GC = 6 cards) → playbook → expand confidence (evidence table 10 rows) → "Inspect on map" → Ghost Round play (T+ 0.00 → 1.53 s, cast count 1/2) → round pill switch (resets to 0.00 s) → scrub pin jump (3.25 s); counter layer switch (`Gap / Traffic / Coverage / Clear spots`, 8 spot markers, 5 lane rows, 8 clear-spot rows); self-scout rows load all 15 cards; Scout Card PDF = 65.9 KB, 1 page.

Screenshots are our own app output (allowed to commit); the maps are our data-derived schematic footprints — no Riot minimap artwork is included.
