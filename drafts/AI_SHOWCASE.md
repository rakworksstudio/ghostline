# AI_SHOWCASE.md — How Junie (JetBrains AI Coding Agent) built GHOSTLINE

> Bonus entry: **Best AI-Powered Workflow Story** (Cloud9 × JetBrains: Sky's The Limit 2026).
> Rule: fill only with **real** logs, prompts and outcomes. Never invent a session.
>
> Live demo: https://ghostline-c94.pages.dev/ · Repo: https://github.com/rakworksstudio/ghostline
> Demo video — workflow story section: 2:14–2:36 of the 2:45 demo (`ghostline-demo-en.mp4`).

## TL;DR

- Tool: **Junie CLI** (JetBrains AI Coding Agent) `26.12.2 (build 4327.12)`, Linux, driven by the project's `.junie/` config + `grid-valorant` skill.
- Free tier: **Junie Lite** was no longer active on 2027-01-01 — the auth probe returned
  `403 NO_LICENSE: No active JetBrains AI subscription was found for this account.`
  (exact error in `.junie-logs/auth_probe_junielite.txt`). With the user's approval the
  agent loop ran over **Junie CLI BYOK** (`--provider openai`, hard cap $1).
- What Junie did: **Task 1** — `pipeline/timeline.py` (Ghost Round timeline builder) +
  `pipeline/tests/test_timeline.py`, session `session-270101-123040-1uok`
  (`.junie-logs/run1_*`); **Task 2** — `pipeline/tests/test_mapcal.py` (107 lines of map
  calibration tests), session `session-270101-123422-1g20` (`.junie-logs/run2_*`);
  **Task 3** — `pipeline/tests/test_confidence.py` (130 lines, confidence engine unit
  tests), session `session-270101-124646-xdlh` (`.junie-logs/run3_*`); **Task 4** —
  `pipeline/tests/test_playbook.py` (154 lines, setup clustering unit + real-data
  integration tests), session `session-270101-124810-1x4p` (`.junie-logs/run4_*`).
- What Junie did **not** write: the rest of the build — the round ingest and map calibration that
  preceded the sessions, the playbook clustering engine, the confidence engine, the
  counter-strat compiler, the React web app and the demo — was written by the lead pair (the
  human's decisions + their AI helper) in the same repository after Task 4. Junie's four tasks
  and one probe remain the only Junie model sessions in the ledger below; no further Junie
  runs are claimed.
- What the human did: product decisions, data-license rules, data-contract fixes
  (Day 1 pipeline and Day 2 calibration), final review, approvals.
- Cost: **$0.3185** OpenAI BYOK total (probe $0.0412 + task 1 $0.0963 + task 2 $0.0550
  + task 3 $0.0546 + task 4 $0.0714) — ledger in `.junie-logs/README.md`.

## Setup that made Junie effective (`.junie/`)

| File | Why it matters |
|---|---|
| `AGENTS.md` + `.junie/playbook.md` | Data contract and definition-of-done up front, so Junie never re-discovered the GRID traps |
| `.junie/rules/data-license.md` | Always-on rule: never commit GRID data, aggregates only — a hard constraint Junie respected in every commit |
| `.junie/skills/grid-valorant/SKILL.md` | Task-specific skill: round reconstruction recipe, gotchas, streaming rules |
| `.junie/commands/verify-data.md`, `/build-pack` | Repeatable checks Junie runs before every commit |

## Session log (chronological — real logs in `.junie-logs/` and `~/.junie/sessions/`)

| Date (KST) | Task | What Junie did | Outcome |
|---|---|---|---|
| 2027-01-01 12:12 | Junie Lite auth probe | Sent one 1-line task with the vault token | `403 NO_LICENSE` — free tier ended 2026-12-31 |
| 2027-01-01 12:19 | BYOK probe (OpenAI, `gpt-6.2-sol`) | “reply READY” | route works, $0.0412 |
| 2027-01-01 12:30–12:32 | **Task 1**: Ghost Round timeline builder (`gpt-6.1-terra`, effort low) | Read `AGENTS.md`, `.junie/playbook.md`, its `grid-valorant` skill and the pipeline modules; wrote `pipeline/timeline.py` (144 lines) + `pipeline/tests/test_timeline.py` (80 lines); ran pytest (22 passed), leak check, both CLI modes | `session-270101-123040-1uok`, $0.0963, transcript + diff in `.junie-logs/run1_*` |
| 2027-01-01 12:34–12:35 | **Task 2**: map calibration tests (`gpt-6.1-terra`, effort low) | Read `pipeline/mapcal.py` + test conventions; wrote `pipeline/tests/test_mapcal.py` (107 lines); ran pytest (28 passed) and leak check | `session-270101-123422-1g20`, $0.0550, `.junie-logs/run2_*` |
| 2027-01-01 12:46–12:47 | **Task 3**: confidence engine tests (`gpt-6.1-terra`, effort low) | Read `pipeline/confidence.py`; wrote `pipeline/tests/test_confidence.py` (130 lines: Wilson, two-proportion z, effective n, verdicts, concentration, precision weighting, patch drift, ordering, determinism); ran pytest and **reported a real production bug** its test exposed (`wilson_interval(10,10)[1] == 0.9999999999999999` instead of `1.0`) without touching the protected file | `session-270101-124646-xdlh`, $0.0546, `.junie-logs/run3_*`; human then fixed the boundary clamp → 40 passed |
| 2027-01-01 12:48–12:49 | **Task 4**: playbook clustering tests (`gpt-6.1-terra`, effort low) | Read `pipeline/playbook.py` + `confidence.py`; wrote `pipeline/tests/test_playbook.py` (154 lines: roles, UV tolerance, similarity/role weight, deterministic clustering, synthetic `build_group`, lookup, real Cloud9 / Cloud9 GC Lotus integration); suite 54 passed, leak check clean | `session-270101-124810-1x4p`, $0.0714, `.junie-logs/run4_*` |
| 2027-01-01 12:50–13:30 | Rest of the build — **not a Junie session** | Playbook engine, confidence engine, counter-strat compiler, 5-screen React app, packs, docs and demo were written by the lead pair, not by Junie. The `.junie/` rules stayed in place as the project's standing contract. | — (no Junie cost) |

## Problems Junie solved (real excerpts)

1. **Ghost Round timeline builder (Task 1, `session-270101-123040-1uok`).** The task prompt
   (`.junie-logs/task_timeline_prompt.md`) fixed the schema; Junie turned it into
   `build_timeline(round_rec, casts, calibration)` with UV conversion, nearest-site plant
   matching and two CLI modes, plus a synthetic unit test and a real-round integration test
   (its own transcript ends with `22 passed`). Full diff: `run1_junie_diff.patch`.
2. **Confidence engine boundary bug (Task 3, `session-270101-124646-xdlh`).** The task
   prompt asked for `wilson_interval(10, 10)[1] == 1.0`. Junie's own run ended with
   `39 passed, 1 failed` and it reported the cause instead of relaxing the assertion:
   *"the upper Wilson bound is `0.9999999999999999`, not exactly `1.0`"* — and noted it
   could not edit the production file under the task rules. The human fixed
   `pipeline/confidence.py` to clamp floating-point noise at the exact 0.0 / 1.0
   boundaries; the suite then passed 40/40. Evidence: `run3_transcript.md`,
   `run3_confidence_tests.json` (`result`), `run3_junie_diff.patch`.
3. **Playbook clustering tests against real Cloud9 data (Task 4, `session-270101-124810-1x4p`).**
   From the prompt alone Junie built synthetic signatures for the 2.5 m UV tolerance,
   the 0.15 role weight and the deterministic leader+medoid clustering, then added an
   integration test that builds the real Cloud9 and Cloud9 GC Lotus groups from
   `.derive/` and asserts cluster naming/order/counts and determinism — 54 passed,
   leak check clean. Evidence: `run4_transcript.md`, `run4_playbook_tests.json`.

## What the human decided (not delegated)

- Product concept, rubric mapping, data-license boundary, sample-size honesty rules, what ships and what does not.

## Lessons (what actually helped, from the logs)

- **The `.junie/` skill was read first, every time.** In `run1_transcript.md` Junie opened
  `.junie/skills/grid-valorant/SKILL.md`, then `AGENTS.md` and `.junie/playbook.md`, before
  touching code — the schema came from the repo instead of guesses, and the task ran to
  `22 passed` in about three minutes for $0.0963.
- **A licence rule it could check itself held.** `.junie/rules/data-license.md` (never commit
  GRID data, aggregates only) made Junie run `scripts/check_no_data_leak.sh` on its own in
  every task; its tests read git-ignored `.derive/` files but wrote nothing derived into the repo.
- **A precise task prompt surfaced a real bug.** Run 3's prompt asked for
  `wilson_interval(10, 10)[1] == 1.0`. Junie's test failed with `0.9999999999999999`, and
  because the task forbade editing production code it *reported* the floating-point boundary
  bug instead of relaxing the assertion — the human clamped `confidence.py` and the suite went 40/40.
- **The free tier can vanish; the agent loop still runs.** Junie Lite answered
  `403 NO_LICENSE` on 2027-01-01. With the user's approval the same Junie CLI agent loop
  (`--provider openai`, hard cap $1) kept the `.junie/` config, skill and commands in play for
  **$0.3185 total** across 851,061 prompt tokens.
- **Narrow tasks beat one broad prompt.** Four self-contained task prompts with explicit
  done-checks (pytest, leak check, both CLI modes) were faster and cheaper than one large prompt.
