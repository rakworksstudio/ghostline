# Junie CLI evidence — GHOSTLINE build (2027-01-01)

Real logs from running **JetBrains Junie CLI 26.12.2 (build 4327.12)** on this repository.
Secrets (API keys, auth tokens) were never written to these files — checked with a
value-match grep before committing.

| File | What it is |
|---|---|
| `auth_probe_junielite.txt` | Junie Lite auth probe with the vault token at 12:12 KST: the free tier had ended on 2026-12-31 (`403 NO_LICENSE: No active JetBrains AI subscription was found for this account.`). Exact error preserved. |
| `task_timeline_prompt.md` | The task prompt handed to Junie for the Ghost Round timeline builder. |
| `run0_byok_probe.json`, `run0_prompt_usage.log` | 1-line "reply READY" probe over OpenAI BYOK (`gpt-6.2-sol`), confirming the route works — $0.0412. |
| `run1_timeline.json` | Junie's JSON result for session `session-270101-123040-1uok` (task: `pipeline/timeline.py` + tests), including `llmUsage` (model, calls, tokens, cost) and the resulting file changes. |
| `run1_prompt_usage.log` | `--log-prompt-usage` line for run 1: 292,273 tokens, cost **$0.0963** (`gpt-6.1-terra`, reasoning effort low). |
| `run1_transcript.md` | Junie session transcript: files read (AGENTS.md, `.junie/playbook.md`, the Grid skill, `pipeline/*.py`), the edit, the verification commands it ran. |
| `run1_junie_diff.patch` | The diff Junie produced (`pipeline/timeline.py`, `pipeline/tests/test_timeline.py`). |
| `task_mapcal_tests_prompt.md` | Task prompt for run 2 (map calibration tests). |
| `run2_mapcal_tests.json` | Junie's JSON result for session `session-270101-123422-1g20` (`pipeline/tests/test_mapcal.py`, 107 lines). |
| `run2_prompt_usage.log` | `--log-prompt-usage` line for run 2: 132,243 tokens, cost **$0.055**. |
| `run2_transcript.md` | Junie session transcript for run 2. |
| `run2_junie_diff.patch` | The diff Junie produced (`pipeline/tests/test_mapcal.py`). |

## Cost ledger (OpenAI BYOK, user-approved cap: $1.00)

| Run | Model | Prompt tokens | Cost |
|---|---|---:|---:|
| 0 — probe | gpt-6.2-sol | 67,861 | $0.0412 |
| 1 — timeline task (`pipeline/timeline.py` + tests) | gpt-6.1-terra (effort low) | 292,273 | $0.0963 |
| 2 — map calibration tests (`pipeline/tests/test_mapcal.py`) | gpt-6.1-terra (effort low) | 132,243 | $0.0550 |
| **Total** | | **492,377** | **$0.1925** |

Junie Lite (free) was unavailable on 2027-01-01, so the JetBrains tool ran through
Junie CLI's BYOK path with the user's approval; the `--provider openai` route keeps
the Junie CLI agent loop, `.junie/` project config and skills in use.
