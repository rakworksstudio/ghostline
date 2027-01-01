# AI workflow evidence (Junie CLI)

This file collects the **hard evidence** of how JetBrains Junie was used to build GHOSTLINE. The narrative version for the Bonus prize lives in [`AI_SHOWCASE.md`](../AI_SHOWCASE.md) at the repo root (to be moved there on Day 9–10 and filled with real session logs).

## What is committed

| Evidence | Path |
|---|---|
| Project rules Junie reads on every task | `AGENTS.md`, `.junie/playbook.md`, `.junie/rules/data-license.md` |
| Custom slash commands | `.junie/commands/verify-data.md`, `.junie/commands/build-pack.md` |
| Task skill (GRID VALORANT recipe + gotchas) | `.junie/skills/grid-valorant/SKILL.md` |
| Junie version used | `26.12.2 (build 4327.12)` — Linux amd64, installed 2027-01-01 |
| Session logs | to append from `~/.junie/logs/` (redact nothing sensitive; no secrets are stored there) |

## Day 0 (2027-01-01) — verified facts

- Installed with the official installer (`curl -fsSL https://junie.jetbrains.com/install.sh | bash`), checksum verified.
- Sandbox quirks solved before the agent could run: no `unzip` binary (a Python `unzip` shim was placed in `~/.local/bin`), and `/tmp` is a 128 MB tmpfs while the Junie archive is 135.5 MB (`TMPDIR` moved to the workspace disk).
- `junie --help` and the interactive TUI start correctly (first frame rendered); **authentication was not attempted** — it needs the user's JetBrains account sign-in (Junie Lite free tier).
- No secrets, tokens or cookies were read, stored or written.

## To fill during the build

- Junie session excerpts for each real problem it solved (with timestamps and commit hashes).
- Before/after diffs, test counts, and what `.junie/` wording changed the agent's behaviour.
