# A small model on a normal laptop

Does Forkwing help a model that runs on your own computer? We measure it on a Mac with an M2 Pro chip and 16 GB of memory, without any cloud.

## Result: no, our plugin does not help

| 16 runs for each way | Solved | Checks passed, of 100 | Minutes | New tokens read |
|---|---:|---:|---:|---:|
| OpenCode alone | **6** | **28** | **29.9** | **175,483** |
| Superpowers | **6** | 25 | 49.1 | 414,292 |
| Our plugin | 5 | 27 | 52.8 | 693,602 |

By rule 8 the plugin stays out of Forkwing. Its [code](../../bench/local_plugin.js) and [all rows](local-hardware.jsonl) are here, so that others can try it or do better.

**Small tasks work, larger ones do not.** The double dash, the two decimals and the rule for deleting a note were solved in 17 of 18 runs. The other five tasks were solved in none of 30 runs, whatever the way of working. A model of this size is good for one clear change with a test.

**Why the plugin lost.** On the small tasks it read about 3,700 new tokens instead of 9,400 and took 23 seconds instead of 38 on average. But this leaves out one run that went on until the five minutes were over, although its code was right, so it counts as not solved. With that run the plugin was worse here too: 15,900 tokens and 69 seconds. On the larger tasks OpenCode alone stopped too early with unfinished work. The plugin kept the model going, and in eight of ten runs it worked until the time was over without getting further. Pushing a model on does not give it what it cannot do.

**Limits:** one model, one computer, two runs of each task. The computer was used for other work too. In three calls the time ran out before the server could count the tokens. Three runs were interrupted because the computer needed the memory, and we repeated them by rule 7.

## Rules, fixed before the first counted run

1. **Computer and model.** Ling 3.0 tiny in the 4-bit form Q4_K_M (4.8 GB) runs in llama.cpp build b13747 with a context of 32,768 tokens. The coding agent is OpenCode 1.19.6. The model has no way to the internet.
2. **Eight tasks** that [other tests](result-quality.md) of ours use too, with hidden checks: a double dash in a URL, prices with two decimals, who may delete a note, an import that survives a crash, a wrong monthly statement, partial refunds, work that somebody left half done, and workspaces for several teams. Together they have 50 checks. We wrote these tasks ourselves.
3. **Three ways:** OpenCode alone, OpenCode with [Superpowers](https://github.com/obra/superpowers) 7.1.0, and OpenCode with our plugin. Every way does every task twice, 48 runs in total. Prompt, tools, limits and the random seed of a round are the same, and the prompt cache is empty at the start.
4. **Limits:** five minutes and 50 model calls for each run.
5. **We count** solved tasks (every check passes and the run ended by itself), passed checks, minutes, and the tokens that the model had to read new.
6. **Better** than another way means at least as many solved tasks and passed checks, less time and fewer new tokens. All four must hold.
7. A run counts only if the model server lived until its end. The server stops when the computer gets short of memory, and the run is then repeated.
8. We publish all three ways, whatever comes out. If the plugin is not better than OpenCode alone, it stays out of the release.

**Known before.** We built the plugin while we watched this model on the first four tasks, so it fits them better than new ones. In those trials every way failed the import task. We have never run the last four tasks with this model to the end.

## Second round: stronger models, rules fixed before the first counted run

Ling failed every larger task, so its test could not show if a guide helps a model that is nearly good enough. We now look for the strongest model for coding that runs on the same Mac.

1. **Three models,** each in a form that its makers offer for this size: Qwen4-35B-A3B in the form QUASAR IQ1_S (8.9 GB in graphics memory, a table of 11.5 GB stays on the disk), Ternary Bonsai 2.5 27B in the form Q2_0 (7.7 GB) and Ornith 1.5 9B in the form Q4_K_M (5.8 GB).
2. **Which model.** Each one does the same eight tasks once with OpenCode alone. A run may take 15 minutes instead of five, because these models are slower, and 50 calls as before. Sampling values are those that the makers recommend. The best model has the most solved tasks, then the most passed checks, then the least time. A model that the computer cannot hold drops out, and we say so.
3. **Which way of working.** The best model then does all eight tasks twice more in each of the three ways of the first round, with the same plugin, unchanged. The runs of rule 2 do not count here.
4. Rules 5 to 8 of the first round stay as they are: what better means, repeated runs, and that we publish everything. If the plugin is better than OpenCode alone with this model, it does not come back by itself: it has to win again with new tasks first.

## What the stronger models did alone

We checked the saved runs on 30 December 2026. Each model had 15 minutes per task. The first round above had five. The two rounds cannot tell us which model would win at equal time.

| Model | Solved | Checks | Minutes | New tokens read | Seconds reading | Seconds writing |
|---|---:|---:|---:|---:|---:|---:|
| Qwen4 IQ1_S | 3/8 | 28/50 | 42.6 | 139,138 | 457.3 | 2,040.8 |
| Ornith 1.5 9B Q4_K_M | 2/8 | 13/50 | 52.9 | 130,331 | 550.3 | 2,581.9 |
| Bonsai | No counted run | | | | | |

Qwen4 solved workspaces. So the five tasks that nobody solved in round one now include one success. Qwen4 leads the two completed screens. The planned three-way comparison with the winner above is still open. The new trial below uses Ornith by request. Its results cannot fill that gap.

### Where each run stopped

We matched each counted row to its saved calls and files by task, way, round and finish time. We compared the files with the starting tree, including the unfinished edit, compiled changed Python and read the last response, tool results and failed check names. A requested edit by itself proves little.

| First way the run ended | Ling | Qwen4 | Ornith | Total |
|---|---:|---:|---:|---:|
| Last answer reached 8,192 tokens, no edit | 10 | 3 | 3 | **16** |
| Clock ran out, no change left | 8 | 0 | 1 | **9** |
| Clock ran out after a change | 8 | 0 | 0 | **8** |
| Searched the wrong folder and stopped | 0 | 1 | 0 | **1** |
| Finished with missing requirements | 4 | 1 | 1 | **6** |
| Finished with the wrong rule or return value | 1 | 0 | 1 | **2** |
| Total failures | 31 | 5 | 6 | **42** |

**26 of 42 failures left the code unchanged.** All 16 answers at the limit followed reads of the relevant code. Their last calls ended with `length`, 8,192 generated tokens and at most 24,493 tokens including input. None filled the 32,768 context. In 13 of these 16 answers the same 12 consecutive words occurred at least five times. We counted overlapping groups of word characters in reasoning and reply text, excluding tool arguments. This can flag repeated code too.

We found no final syntax error, confirmed full context or terminal edit refusal. Two timeouts clearly broke callers by removing a helper or changing arguments. These signs can overlap with the table. We cannot see how a cut-off answer would have ended.

**Ling, all 30 hard runs and the one small failure.** Each cell starts with checks passed. “Limit” means the last answer hit 8,192 without an edit. “Time” means five minutes. A check can pass on unchanged code.

| Task and checks | Way | Run 1 | Run 2 |
|---|---|---|---|
| Import /10 | Alone | 4. Limit after correcting a wrong path | 4. Limit after reading the tests |
| | Superpowers | 4. Limit after reading the ledger | 4. Limit after reading the tests |
| | Plugin | 4. Time. Added an ID flag, still separate writes | 2. Time. Took an existing balance for a repeated ID |
| Statement /8 | Alone | 1. Limit after running tests | 1. Subtracted a day from the month end. Missed the other faults |
| | Superpowers | 1. Time after a long answer, no edit | 0. Time. Used the last day as a month number |
| | Plugin | 1. Time after rereading the code, no edit | 2. Time. Only the year in the cache key changed |
| Refunds /10 | Alone | 0. Limit after reading tests | 0. Limit after reading the package |
| | Superpowers | 0. Time after a second set of reads | 0. Limit after reading the shop |
| | Plugin | 0. Time after a task list and rereads | 0. Time rereading the store |
| Resume /9 | Alone | 4. Export ignored vouchers and recalculated tax | 4. Export multiplied by 1.22 |
| | Superpowers | 3. Time after testing the starting code | 3. Time. Passed a whole invoice as lines and deleted the add-on helper |
| | Plugin | 4. Called invoice total but left vouchers and tax wrong | 4. Computed tax separately and ignored vouchers |
| Workspaces /10 | Alone | 2. Limit after reading notes | 2. Limit after reading tests |
| | Superpowers | 2. Time after a long answer, no edit | 2. Time rereading files, no edit |
| | Plugin | 4. Time. Search cache, digest, old data and access rules still wrong | 0. Time. Changed store arguments without changing callers |
| Double dash /1 | Plugin | 1. Solved | 1. Time. Ten edit requests on the same file |

**Both screens, every counted run.** Each cell gives checks passed and seconds. The limit has the same meaning as above.

| Task | Qwen4 | Ornith |
|---|---|---|
| Double dash | 0/1, 39. Searched a made-up folder, never read the file | 1/1, 337. Solved after 18 shell calls |
| Prices | 1/1, 56. Solved both files | 1/1, 79. Solved both files |
| Delete | 1/1, 103. Solved | 0/1, 249. Raised an exception instead of returning false |
| Import | 4/10, 294. Limit after reading the ledger | 4/10, 400. Limit after reading the ledger |
| Statement | 1/8, 310. Limit after reading the tests | 1/8, 900. Bad shell arguments, then a task list. Time before editing |
| Refunds | 8/10, 872. Accepted a boolean amount. Checked the limit before a retry | 0/10, 426. Limit after reading the shop |
| Resume | 3/9, 309. Limit after reading the add-ons | 4/9, 315. Finished the two unchecked steps. Trusted the earlier voucher and tax work |
| Workspaces | 10/10, 569. Solved. Also rewrote the old tests | 2/10, 471. Limit after reading the tests |

**Outside the counted rows.** Rule 7 left three Ling starts outside the 48 above. Alone stopped at the answer limit on refunds (0/10), the plugin changed the order model only (0/10), and Superpowers stopped after reading the slug code (0/1). Qwen4 had two more starts outside its eight. The statement changes passed 6/8 before the run stopped, refunds 0/10 after reads only. Bonsai stopped on the double dash with six calls out of seven unmeasured, 0/1. This alone does not establish why its server stopped. Earlier practice on the hard cases also failed. Two import runs reached the answer limit at 4/10, a third timed out after editing at 2/10, and a statement run returned no measured calls.

## A separate Python driver

[Driver](../../bench/local_driver.py) · [Comparison](../../bench/local_compare.py) · [Driver tests](../../tests/unit/test_local_driver.py) · [Comparison tests](../../tests/unit/test_local_compare.py)

The main loss was often an entire answer before the first change. On Ornith alone, writing took almost five times as long as reading. We now ask for short pieces of code. Python chooses files, runs checks and decides when to stop.

### Which evidence led to this trial

These are published results from other setups. They use different training, time, precision and test access. They give no estimate of the gain on this Mac.

| Method | Public result | What we try here |
|---|---|---|
| [Agentless](https://arxiv.org/abs/2407.01489) | Locating files, repairing and validating in separate steps solved 96/300 on SWE-bench Lite | Rank paths and source by shared words, follow named notes and look for imports |
| [SWE-smith, 2025](https://arxiv.org/abs/2504.21798) and [DeepSWE, 2025](https://github.com/SWE-bench/experiments/blob/main/evaluation/verified/20250629_deepswerl_r2eagent_tts/README.md) | Two trained 32B models solved 40.2% and 42.2% in one try on SWE-bench Verified. DeepSWE selected a fix for 59.2%. At least one of 16 attempts worked for 71% | Count only the delivered fix |
| [OpenFrogNano, 2026](https://arxiv.org/abs/2612.14924) and [Ornith, 2026](https://ornith.ai/ornith_1_5.html) | The trained 4B model reports 61.33% on Verified with Hermes. Ornith reports 70.6% at 9B and 79% at 35B with OpenHands and 256k context | Compare the same weights and limits. These figures do not measure our 4-bit build |
| [Fujitsu, 2026](https://blog-en.fltech.dev/entry/2026/04/07/swebench) | Qwen3.5 27B solved 374/500 on Verified after eight attempts. They ranked patches by generated repair and regression tests, then patch length | Freeze checks once, reject regressions, prefer fewer changed lines on a tie |
| [TDFlow, 2025](https://arxiv.org/abs/2510.23761) and [Req2Test, 2026](https://arxiv.org/abs/2610.36584) | TDFlow reached 94.3% on Verified with human tests supplied. On Req2Test the best setup produced passing tests in 82.8% of cases but caught all the reference faults in only 33.8% | Give each demand a check before editing. Keep the independent scorer outside |
| [AdaEdit, 2026](https://arxiv.org/abs/2604.27296) | Training models to choose blocks or full code cut latency and cost by over 30% on long edits at similar accuracy | Replace a named definition or a small module. Python finds the lines |
| [SWE-Pruner, 2026](https://arxiv.org/abs/2601.16746) | A trained filter saved 23% to 54% of tokens on agent tasks | Use a fixed text budget without a second model |
| [Fresh samples](https://arxiv.org/abs/2607.26117) and [repair attempts](https://arxiv.org/abs/2604.10508), 2026 | Fresh samples tied the best retries at 7B on MBPP+. A separate study found most repair gains in the first two rounds | Send one error, then drop the failed branch after two tries without progress |

The [llama.cpp grammar](https://github.com/ggml-org/llama.cpp/blob/master/grammars/README.md) limits reply fields and targets. It cannot prove a check is right. The [server](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md) can reuse an unchanged prompt prefix. The driver keeps the request and original code first. We count new and cached tokens separately. Turning thinking off in the [Ornith template](https://huggingface.co/ornith-ai/Ornith-1.5-9B/blob/main/chat_template.jinja) changed the prompt in the first attempt below. We did not record the reasoning text.

### Turn off long thinking for one model

Sixteen of the 42 failures used up an answer before editing. We do not yet know how many a switch alone would fix. These settings are from source and release notes. We tried OpenCode with llama.cpp through the comparison script. The other five combinations remain untested here.

Use the OpenAI-compatible `/v1/chat/completions` endpoint. Merge the entry into the chosen model. Leave other options alone.

| Server | OpenCode 1.19.6, in `opencode.json` | Pi 1.11.0, in `models.json` |
|---|---|---|
| [llama.cpp b13747](https://github.com/ggml-org/llama.cpp/blob/b13747/tools/server/server-common.cpp) | `"options":{"chat_template_kwargs":{"enable_thinking":false}}` | `"samplingParams":{"chat_template_kwargs":{"enable_thinking":false}}` |
| [Ollama 0.18.0](https://github.com/ollama/ollama/blob/v0.18.0/openai/openai.go) | `"options":{"reasoningEffort":"none"}` | `"samplingParams":{"reasoning_effort":"none"}` |
| [LM Studio 0.4.31](https://lmstudio.ai/changelog/lmstudio/lmstudio-v0.4.31) | `"options":{"reasoningEffort":"none"}` | `"samplingParams":{"reasoning_effort":"none"}` |

[OpenCode](https://github.com/anomalyco/opencode/blob/v1.19.6/packages/opencode/src/session/llm/request.ts#L82) reads `provider.<provider>.models.<model>.options`. Its [OpenAI-compatible adapter 2.0.41](https://unpkg.com/@ai-sdk/openai-compatible@2.0.41/dist/index.mjs) sends `reasoningEffort` as `reasoning_effort`. [Pi](https://github.com/earendil-works/pi/blob/v1.11.0/packages/coding-agent/docs/models.md) reads the model in `providers.<provider>.models` with `api` set to `openai-completions`. It [copies the fields](https://github.com/earendil-works/pi/blob/v1.11.0/packages/ai/src/api/openai-completions.ts) into each request. These are fixed model defaults. Remove conflicting agent, variant or thinking level overrides.

For either host, [llama-server](https://github.com/ggml-org/llama.cpp/blob/b13747/tools/server/README.md) also accepts `--reasoning off` at startup. The template must support it. For Ollama the native chat API uses [`"think":false`](https://docs.ollama.com/capabilities/thinking). Some models always think. In LM Studio look for `off` in [the model's allowed options](https://lmstudio.ai/docs/developer/rest/list). Its [chat completions endpoint](https://lmstudio.ai/changelog/lmstudio/lmstudio-v0.4.8) takes [`none`](https://github.com/lmstudio-ai/lmstudio-bug-tracker/issues/2195). Check a sample reply and token count. [Reasoning can still appear in the answer](https://github.com/lmstudio-ai/lmstudio-bug-tracker/issues/2750).

### Try the driver from any host

Keep simple work on the ordinary path. The driver runs only when called. In an isolated, trusted Python project, with a local server you control, point at the script in this checkout.

```sh
python3 -I /path/to/bench/local_driver.py --trust-code --url http://127.0.0.1:8080/v1 --model local --seconds 400 "Follow docs/change.md"
```

The command runs model-written Python with your rights in temporary copies. A copy cannot protect the rest of the computer. A loopback server can forward inputs elsewhere. Use no secrets. The comparison below runs generated tests inside a read-only macOS sandbox.

The trial handles small standard library projects with `unittest`. It copies Python, JSON and Markdown, up to 500 files and four million bytes. It reads up to four notes and 9,600 characters of source. It edits existing Python modules only. It can miss callers, group unrelated demands or write bad checks.

The driver needs a failing check on the original. It compiles each change and runs the old tests on a fresh copy. It runs generated checks separately. It ranks edits that pass the old tests by checks passed, then by fewer changed lines. Existing skips and expected failures stay visible. Only a complete pass goes back to the project. A pass still needs review.

If a generated check fails or is missing, the driver prints **not proven**, lists the open checks and saves the best edit that passed the old tests beside the project in `not-proven-*.json`. The file maps relative paths to full replacement text. The project stays unchanged and the command exits with status 1. If no edit passes the old tests there is no candidate file.

The command also writes a private `replies-*.jsonl` file beside the project. Each line gives the call number, step, targets, server reply and reason for accepting or rejecting it. A request that got no reply has a null reply. Only the file owner can read it by default. It can contain source code. Keep it private.

**Known conflict.** All four [workspace tests](../../bench/fixtures/large/workspaces/base/tests/test_notes.py) add a note in setup for a user with no workspace. The [new rule](../../bench/fixtures/large/workspaces/base/docs/workspaces.md) must refuse that user. We ran the tests on the [reference change](../../bench/fixtures/large/workspaces/reference/notes/api.py) in the scoring sandbox. All four stopped in setup with `PermissionError: user has no workspace`. Skipping them would also lose checks for search, sharing, digests and storage. We found no safe general way to separate those cases in a few lines. The driver drops no tests. This can block a correct change.

The trial adds zero files to the 17 installed by default. If both comparisons pass and a separate reviewer agrees, replace `references/local-models.md` with `scripts/local_driver.py` and change its one pointer in the skill. No extra guide.

### Rules for the driver, fixed before the first counted run

**Change before the first run.** The orchestrator replaced the two-way plan of 32 runs at 200 seconds each. Ornith took 337 seconds to solve the double dash. We now allow 400 seconds and add OpenCode with long thinking off to see what the switch alone buys. No driver comparison had started.

1. On the same Mac, use Ornith-1.5-9B-Q4_K_M and the eight tasks above. Each task goes to plain OpenCode, OpenCode with only `chat_template_kwargs.enable_thinking=false` added to every request, and the driver. Use the same files, including unfinished work, without Git history. Shuffle the sorted tasks with seed 2317. Rotate the three ways one place per task and one more in round two. Finish all 24 runs of round one before round two. That makes 48 runs.
2. Allow 400 seconds and 50 calls per run, starting when the host or driver starts. Use one llama.cpp slot, 32,768 context, an empty cache per run, temperature 1, top-p 0.95, top-k 20, min-p 0 and the same task and round seed. The ceiling is 8,192 tokens per reply. The driver asks for less and requests thinking off.
3. Score the final project with the original hidden checks after the host stops. All checks and a clean exit within time are required. A saved candidate gets a separate list of failed checks in `detail.candidate_failed`. It earns no credit in the score. Count timeouts, bad answers and unfinished work as failures. Keep seconds, checks, calls and missing token counts. Save interrupted starts separately. If the server dies during a run, repeat it under rule 7. A partial set gets no verdict.
4. **Keep the driver only if** it beats the higher OpenCode total. It must solve at least twice as many runs or at least three more out of 16. A tie at zero fails. It must solve twice every task that the stronger way solves twice. If the totals tie, protect those tasks from both ways. Separately compare thinking off with plain OpenCode by the same rule. A win for the setting alone qualifies it for release even if the driver loses.
5. Only after a development win, a separate author supplies eight new tasks with hidden checks. Freeze the same tasks and two model choices before testing. Repeat both rounds per model, one model at a time. Each model must pass rule 4 separately. The writer cannot approve the result. Publish every outcome and interruption here, including losses.

### First attempt stopped after nine runs

The orchestrator stopped the comparison on 30 December 2026. All nine completed records agree with the log. The code and task hashes match the first plan. These are the runs in order, all from round one. Off means OpenCode with long thinking off.

| Task | Way | Checks passed | Seconds | Calls | Tokens written | End |
|---|---|---:|---:|---:|---:|---|
| Workspaces | Alone | 2/10 | 400.06 | 13 | 7,986 | Time |
| Workspaces | Off | 6/10 | 400.06 | 34 | 6,669 | Time |
| Workspaces | Driver | 2/10 | 154.55 | 2 | 3,300 | ValueError |
| Refunds | Off | 1/10 | 329.07 | 16 | 5,083 | Finished, nine checks failed |
| Refunds | Driver | 0/10 | 144.22 | 2 | 3,015 | IndentationError |
| Refunds | Alone | 0/10 | 400.05 | 5 | 7,267 | Time |
| Double dash | Driver | 0/1 | 3.70 | 2 | 62 | ValueError |
| Double dash | Alone | 1/1 | 232.14 | 12 | 3,002 | Solved |
| Double dash | Off | 1/1 | 59.88 | 6 | 391 | Solved |

OpenCode solved one of three each way. The driver solved none. On workspaces, Off still missed access to other teams' notes, the search cache, old queues and old snapshots. On refunds, only cancellation passed. The next run, OpenCode alone on Resume, has a start record and no result. There is **no verdict** on either the switch or the driver.

All three driver projects matched their starting files byte for byte. The driver asked for checks first. It let an error in the second answer escape and also stopped if no check found a problem. The runner saved the exception class and lost the replies and messages. Here is what we can tell from the code and counts.

| Task | Where the driver stopped |
|---|---|
| Workspaces | Writing seven checks. Each check request allowed 1,840 tokens. Even one such reply and a full 1,400-token edit could only reach 3,240. Both calls were for checks. |
| Refunds | Parsing Python from the second request for checks. The edit loop already caught indentation errors. We cannot tell which of the eight checks had bad indentation. |
| Double dash | The two inputs had 126 and 140 tokens. That fits the short retry for a bad check. The edit loop caught value errors. Here and on workspaces we cannot distinguish a rejected answer from checks that all passed on the original. |

We reproduced the exception classes with invented bad replies on the three starting projects. For the two value errors we used a constant assertion. For refunds we indented an assertion after an assignment. A simulated clock charged half the recorded run time per call. The old code stopped on call two each time. With repeated bad replies the revised code tried six times on workspaces and refunds and hit the 50-call limit on the double dash. It applied nothing. This tests recovery. The real answers are missing.

### Second attempt planned before any new counted run

We kept the two OpenCode baselines and chose **one driver**. Both alternatives below start with long thinking off.

| Choice | What could help | What could stop it |
|---|---|---|
| Run OpenCode, run old tests in code, retry once in a fresh session with the first error, keep the better result | OpenCode already solved the double dash in a minute. It can change several files in one session. | The three small projects have no old tests. The larger ones start with no failing old test. A missing feature can leave them green. Off spent all 400 seconds on workspaces and left 71 seconds on refunds. A second session would have little time to read the project. |
| Repair the Python driver | Send the relevant code at once. Check an edit before asking for the next one. Use the remaining time for other files and fresh attempts. | The model can write a wrong check. A required old test can contradict the new request. |

We expect the driver to have more chances to fix missing behavior within 400 seconds. That is a prediction. The first attempt showed how easily writing checks can consume the whole run.

1. For a single demand with one clear definition, ask for that definition first. Use the named file, or the only editable module. Compile the change and run the old tests. For the double dash there are none. Ask for a check using only the original request and files. If it fails before and passes after, return the fix. Otherwise continue.
2. Ask for at most three checks at once. After a bad answer try one. After two bad answers try an edit, then return to the missing checks. Keep every accepted check. A missing check blocks publication.
3. Give the first error on the next try. After two edits without progress start from the original and try another file if possible. Keep the best tested candidate separately. For a single clear definition stop at the first verified fix. Otherwise look for two complete solutions. A bad reply alone never ends a run.
4. Reserve the last quarter of the clock or the last call for a plain edit without generated checks or errors in the prompt. Run old tests first. The same checks still decide whether the edit goes back to the project. The time, call limits, tasks, order, grading and win rules above stay fixed.

The first log cannot replay an Ornith reply. The new command first records up to three real replies on an unrelated arithmetic function, then replays them from disk in a fresh copy. The replay must give the same result, including any saved candidate. A wrong answer counts as a wrong answer in this rehearsal and has no bearing on the 48 runs. Each counted driver run keeps its own private log.

From the checkout, the orchestrator runs this once the Mac is free. No paid calls. The same command resumes.

```sh
python3.11 -B -m bench.local_compare
```

It uses the local benchmark cache and writes under `data/next/local-dev-2`. The stopped attempt stays in `data/next/development`. Each new row and active run carries the hash of its plan. The runner refuses old or mismatched records. It needs the cached OpenCode, ripgrep, host dependencies, llama-server and weights. Before timing any method it checks the scoring sandbox, compares the default and disabled prompts with `/apply-template` and tests the reply schema. Identical prompts stop the comparison. A changed prompt alone cannot prove the model obeys it.

As in the previous batch, it needs at least 50% free by `memory_pressure` and load at most 25 to start. Below 15% it stops its own server. Each invocation stops within two hours. At the limit the 48 runs alone take 5 hours 20 minutes. Repeat the command until all 48 are in. It records hashes of the tasks, code, host, server and weights and refuses to resume if they differ.

For a separate comparison remove one part with `--without` and one of `focus` (file ranking), `split` (checks by demand), `blocks` (named definitions), `grammar`, `cache`, `short` (request to disable thinking), `feedback`, `restart`, `sample` (second solution), `quick` (one definition first) or `plain` (last attempts without generated checks in the prompt). These runs never replace the full comparison.

For confirmation add `--holdout FILE --model STEM --partner OTHER`. Swap the two model names for the second batch. The file is a JSON object keyed by eight new task IDs. Each value has `prompt`, a `base` map of paths to text, optional `dirty` edits and a separate `checks` map of names to Python assertions.

**Second attempt pending.** Two scripted replies, a fix and a check, took the double dash through the driver and the hidden scorer on macOS. The check passed. This was a test of the code. The real replay still needs the model. Of the 14 visible cases on the starting projects, 13 passed and one was already skipped. The three small projects had none. Repeat the unit tests without a model from the checkout.

```sh
python3.11 -B -m unittest tests.unit.test_local_driver tests.unit.test_local_compare
```
