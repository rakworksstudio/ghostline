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
| `task_confidence_tests_prompt.md` | Task prompt for run 3 (Day-4 confidence engine tests). |
| `run3_confidence_tests.json` | Junie's JSON result for session `session-270101-124646-xdlh` (`pipeline/tests/test_confidence.py`, 130 lines); its own verification found one failing assertion: `wilson_interval(10, 10)[1]` returned `0.9999999999999999` instead of `1.0` — a real floating-point boundary bug in `pipeline/confidence.py`. |
| `run3_prompt_usage.log` | `--log-prompt-usage` line for run 3: 171,499 tokens, cost **$0.0546** (`gpt-6.1-terra`, reasoning effort low). |
| `run3_transcript.md` | Junie session transcript for run 3 (read `confidence.py`, wrote the tests, ran pytest, reported the boundary bug instead of hiding it). |
| `run3_junie_diff.patch` | The diff Junie produced (`pipeline/tests/test_confidence.py`). |
| `task_playbook_tests_prompt.md` | Task prompt for run 4 (Day-3 playbook clustering tests). |
| `run4_playbook_tests.json` | Junie's JSON result for session `session-270101-124810-1x4p` (`pipeline/tests/test_playbook.py`, 154 lines, unit + real Cloud9 / Cloud9 GC integration tests); suite 54 passed. |
| `run4_prompt_usage.log` | `--log-prompt-usage` line for run 4: 187,185 tokens, cost **$0.0714**. |
| `run4_transcript.md` | Junie session transcript for run 4. |
| `run4_junie_diff.patch` | The diff Junie produced (`pipeline/tests/test_playbook.py`). |

## Cost ledger (OpenAI BYOK, user-approved cap: $1.00)

| Run | Model | Prompt tokens | Cost |
|---|---|---:|---:|
| 0 — probe | gpt-6.2-sol | 67,861 | $0.0412 |
| 1 — timeline task (`pipeline/timeline.py` + tests) | gpt-6.1-terra (effort low) | 292,273 | $0.0963 |
| 2 — map calibration tests (`pipeline/tests/test_mapcal.py`) | gpt-6.1-terra (effort low) | 132,243 | $0.0550 |
| 3 — confidence engine tests (`pipeline/tests/test_confidence.py`, found Wilson boundary bug) | gpt-6.1-terra (effort low) | 171,499 | $0.0546 |
| 4 — playbook clustering tests (`pipeline/tests/test_playbook.py`) | gpt-6.1-terra (effort low) | 187,185 | $0.0714 |
| **Total** | | **851,061** | **$0.3185** |

Junie Lite (free) was unavailable on 2027-01-01, so the JetBrains tool ran through
Junie CLI's BYOK path with the user's approval; the `--provider openai` route keeps
the Junie CLI agent loop, `.junie/` project config and skills in use.
