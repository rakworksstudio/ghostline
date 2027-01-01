# AI workflow evidence (Junie CLI)

This file collects the **hard evidence** of how JetBrains Junie was used to build GHOSTLINE. The narrative version for the Bonus prize lives at the repo root: [`AI_SHOWCASE.md`](../AI_SHOWCASE.md) (same copy kept in `drafts/AI_SHOWCASE.md`).

## What is committed

| Evidence | Path |
|---|---|
| Project rules Junie reads on every task | `AGENTS.md`, `.junie/playbook.md`, `.junie/rules/data-license.md` |
| Custom slash commands | `.junie/commands/verify-data.md`, `.junie/commands/build-pack.md` |
| Task skill (GRID VALORANT recipe + gotchas) | `.junie/skills/grid-valorant/SKILL.md` |
| Junie version used | `26.12.2 (build 4327.12)` — Linux amd64, installed 2027-01-01 |
| Real session logs (prompts, JSON results, usage, transcripts, diffs) | `.junie-logs/` (see its `README.md` for the index and cost ledger) |

## Day 0 (2027-01-01) — verified facts

- Installed with the official installer (`curl -fsSL https://junie.jetbrains.com/install.sh | bash`), checksum verified.
- Sandbox quirks solved before the agent could run: no `unzip` binary (a Python `unzip` shim was placed in `~/.local/bin`), and `/tmp` is a 128 MB tmpfs while the Junie archive is 135.5 MB (`TMPDIR` moved to the workspace disk).
- `junie --help` and the interactive TUI start correctly (first frame rendered).

## Day 1–2 (2027-01-01) — real sessions

| Time (KST) | What ran | Result | Evidence |
|---|---|---|---|
| 12:12 | `junie --auth $JUNIE_AUTH_TOKEN` (vault token), 1-line task | **Failed: Junie Lite free tier is no longer active on 2027-01-01.** HTTP `403 NO_LICENSE` — *"No active JetBrains AI subscription found. To use Junie, you need an active JetBrains AI or JetBrains AI Pro subscription…"*. Exact error saved. | `.junie-logs/auth_probe_junielite.txt` |
| 12:19 | BYOK route approved by the user (OpenAI key from vault, hard cap $1). Probe: "reply READY", `--provider openai --model gpt-6.2-sol --log-prompt-usage --output-format json` | Worked. 67,861 prompt tokens, **$0.0412**. | `.junie-logs/run0_byok_probe.json`, `run0_prompt_usage.log` |
| 12:30–12:32 | **Task 1** — `pipeline/timeline.py` (Ghost Round timeline builder: freeze-time standing, 0–25 s setup casts, aim, plant + site) and `pipeline/tests/test_timeline.py`. Session `session-270101-123040-1uok`, model `gpt-6.1-terra` (effort low), 30-step cap. | Junie read `AGENTS.md`, `.junie/playbook.md`, its `grid-valorant` skill and the pipeline modules; wrote 144 lines + 80 lines of tests; ran `pytest` (22 passed), `scripts/check_no_data_leak.sh` (clean) and the CLI in both modes. 292,273 prompt tokens, **$0.0963**. | `.junie-logs/run1_timeline.json`, `run1_prompt_usage.log`, `run1_transcript.md`, `run1_junie_diff.patch` |
| 12:34–12:35 | **Task 2** — `pipeline/tests/test_mapcal.py` (synthetic anchor calibration, k-means, affine-fit availability, real `calibration.json` check). Session `session-270101-123422-1g20`, same model. | 107 lines of tests; ran pytest (28 passed) and the leak check. 132,243 prompt tokens, **$0.0550**. | `.junie-logs/run2_mapcal_tests.json`, `run2_prompt_usage.log`, `run2_transcript.md`, `run2_junie_diff.patch` |

BYOK total for the day: **$0.1925** of the $1.00 cap. Junie Lite (free) did not work, so
the JetBrains agent loop still runs, but its LLM calls go through the user's OpenAI key
(`--provider openai`); `.junie/` configuration and skills were read and followed in both
the probe and the real task.

### What the `.junie/` config changed in the session

- The `grid-valorant` skill was the **first** thing Junie read (`run1_transcript.md`), followed by
  `AGENTS.md`, `.junie/playbook.md` and the pipeline modules — it took the round/cast schema
  from the code instead of asking.
- The data-license rule held: Junie read the git-ignored `.derive/` files for its test but
  wrote nothing derived into the repo and ran `scripts/check_no_data_leak.sh` itself.
- The playbook's definition-of-done made it run `python pipeline/probe_rounds.py 2972936`
  as the smoke test and `pytest -q pipeline/tests` before reporting.

## To fill during the build

- Further real sessions (Days 3–8: setups, confidence engine, counter compiler, web app) with their session ids, costs and diffs.
- Before/after diffs that show where a `.junie/` wording changed Junie's behaviour.
