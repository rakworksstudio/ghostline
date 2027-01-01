# AI_SHOWCASE.md — How Junie (JetBrains AI Coding Agent) built GHOSTLINE

> Bonus entry: **Best AI-Powered Workflow Story** (Cloud9 × JetBrains: Sky's The Limit 2026).
> Rule: fill only with **real** logs, prompts, commit hashes and outcomes. Never invent a session.

## TL;DR

- Tool: **Junie CLI** (JetBrains AI Coding Agent) on **Junie Lite** (free tier for every JetBrains account), verified version `26.12.2 (build 4327.12)`, Linux.
- What Junie did: _to fill_ (e.g. X% of pipeline code, Y tests, Z UI components).
- What the human did: product decisions, data-license rules, final review, approvals.
- Cost: $0 (Junie Lite).

## Setup that made Junie effective (`.junie/`)

| File | Why it matters |
|---|---|
| `AGENTS.md` + `.junie/playbook.md` | Data contract and definition-of-done up front, so Junie never re-discovered the GRID traps |
| `.junie/rules/data-license.md` | Always-on rule: never commit GRID data, aggregates only — a hard constraint Junie respected in every commit |
| `.junie/skills/grid-valorant/SKILL.md` | Task-specific skill: round reconstruction recipe, gotchas, streaming rules |
| `.junie/commands/verify-data.md`, `/build-pack` | Repeatable checks Junie runs before every commit |

## Session log (chronological — fill from `~/.junie/logs/` and `~/.junie/sessions/`)

| Date | Task | What Junie did | Outcome / commit |
|---|---|---|---|
| 2027-01-01 | _Day 0 setup_ | _to fill_ | — |
| 2027-01-02 | _Pipeline_ | _to fill_ | — |

## Three problems Junie solved (real excerpts)

1. **The live game is `games[-1]`.** _to fill with real log excerpt + diff_
2. **Round number on the round actor.** _to fill_
3. **Halftime side switch.** _to fill_

## What the human decided (not delegated)

- Product concept, rubric mapping, data-license boundary, sample-size honesty rules, what ships and what does not.

## Lessons

- _to fill after the build: what wording in `.junie/` changed Junie's output; what failed and was fixed; how Plan mode vs direct tasks were split._
