# Local pilot, 22 December 2026

**One of 120 runs passed. This pilot cannot rank the workflows.** The single pass belongs to Oh My OpenAgent. Forkwing passed none.

We ran five workflows on eight short tasks, three times each, with OpenCode 1.19.6 and a local 4B model, Qwen3-4B-Instruct-2507. No paid model was used. Every run counts, including failures and timeouts.

| Workflow | Passed | Tokens | Median seconds | p95 seconds | Runs with edits | Runs with workers | Runs that asked for a skill |
|---|---:|---:|---:|---:|---:|---:|---:|
| Native agent | 0 of 24 | 342,523 | 25.7 | 52.2 | 0 | 1 | 0 |
| Superpowers 7.1.0 | 0 of 24 | 304,640 | 35.6 | 45.9 | 0 | 1 | 1 |
| Oh My OpenAgent 5.1.172 | 1 of 24 | 2,318,582 | 121.7 | 300.0 | 1 | 9 | 0 |
| Forkwing generic | 0 of 24 | 330,547 | 26.3 | 71.3 | 0 | 3 | 0 |
| Forkwing adaptive | 0 of 24 | 349,302 | 26.1 | 40.0 | 1 | 0 | 0 |

Oh My OpenAgent also had the only three timeouts. All token counts are complete. No run ended with a conflict or a leftover process.

## Why almost everything failed

The prompts are short, such as “Fix the greeting typo.” The model usually asked which file to edit instead of looking. Only 2 of 120 runs tried an edit. We checked the saved answers for tool calls that the server might have missed and found none. The model, not the test setup, explains the result.

Forkwing never loaded, so this pilot says nothing about its instructions. A quick failure also looks fast and cheap. Do not read the time and token columns as an advantage.

## What this means for a confirmation

The [joint gate](../older/comparison.md#joint-competitive-analysis) needs more passes and fewer conflicts than each competitor. Here no workflow had a conflict and almost none passed. In 200 simulated studies per size, none passed the gate at 40 to 3,000 repositories. A confirmation with this model and these tasks is not feasible. Paid models show the [opposite problem](../older/activation.md#larger-tasks-with-paid-models): they passed every clear task without help. A useful study needs tasks between these two extremes.

## Limits

- The analysis was written after 22 of the 120 runs had been seen and was not changed after the last run.
- The model had a money cost of zero, so the cost part of the gate cannot be tested.
- Offline runs cut Oh My OpenAgent off from its remote services.
- A conflict means that two sessions tried to edit the same file with an edit tool. Edits through the shell are not detected.
- The skill column counts explicit requests. Instructions that a plugin adds by itself are not counted.
- Eight tasks are too few for reliable intervals.

The [records](local-pilot.jsonl) hold one line per run without prompts or answers. The number of extra files replaces their names. Run it with [`bench/local_pilot.py`](../../bench/local_pilot.py) and summarize it with [`bench/pilot_report.py`](../../bench/pilot_report.py).
