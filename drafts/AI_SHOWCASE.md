# AI_SHOWCASE.md — How Junie (JetBrains AI Coding Agent) built GHOSTLINE

> Bonus entry: **Best AI-Powered Workflow Story** (Cloud9 × JetBrains: Sky's The Limit 2026).
> Rule: fill only with **real** logs, prompts, commit hashes and outcomes. Never invent a session.

## TL;DR

- Tool: **Junie CLI** (JetBrains AI Coding Agent) `26.12.2 (build 4327.12)`, Linux.
- Free tier: **Junie Lite** was no longer active on 2027-01-01 — the auth probe returned
  `403 NO_LICENSE: No active JetBrains AI subscription was found for this account.`
  (exact error in `.junie-logs/auth_probe_junielite.txt`). With the user's approval the
  agent loop ran over **Junie CLI BYOK** (`--provider openai`, hard cap $1).
- What Junie did: **Task 1** — `pipeline/timeline.py` (Ghost Round timeline builder) +
  `pipeline/tests/test_timeline.py`, session `session-270101-123040-1uok`
  (`.junie-logs/run1_*`); **Task 2** — `pipeline/tests/test_mapcal.py` (107 lines of map
  calibration tests), session `session-270101-123422-1g20` (`.junie-logs/run2_*`).
  More tasks to be added on Days 3–8.
- What the human did: product decisions, data-license rules, data-contract fixes
  (Day 1 pipeline and Day 2 calibration), final review, approvals.
- Cost: **$0.1925** OpenAI BYOK total (probe $0.0412 + task 1 $0.0963 + task 2 $0.0550) — ledger in
  `.junie-logs/README.md`.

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
| 2027-01-02+ | Days 3–8 | _to fill_ | — |

## Problems Junie solved (real excerpts)

1. **Ghost Round timeline builder (Task 1, `session-270101-123040-1uok`).** The task prompt
   (`.junie-logs/task_timeline_prompt.md`) fixed the schema; Junie turned it into
   `build_timeline(round_rec, casts, calibration)` with UV conversion, nearest-site plant
   matching and two CLI modes, plus a synthetic unit test and a real-round integration test
   (its own transcript ends with `22 passed`). Full diff: `run1_junie_diff.patch`.
2. _to fill with the next real session._
3. _to fill._

## What the human decided (not delegated)

- Product concept, rubric mapping, data-license boundary, sample-size honesty rules, what ships and what does not.

## Lessons

- _to fill after the build: what wording in `.junie/` changed Junie's output; what failed and was fixed; how Plan mode vs direct tasks were split._
