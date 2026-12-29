# Does a file hint help a local coding agent?

This is unreleased work on two public development tasks. [Source and exact prompts](../../bench/demo/README.md#requests) · [Per-call records](../assets/checked-edits.jsonl) · [Earlier experiment](local-pair.md)

## What changed

We replayed the same export and heading requests after the original model repeatedly searched for files and replaced a module with an incomplete fragment. The candidate shortens the entry instructions from 2,240 to 1,784 bytes. The optional [focus command](../../skills/forkwing/references/repository.md#find-a-file-when-search-stalls) searches an explicit file list for a literal from the request. When exactly one file matches, it returns a read hint. On a repeated request with the previous key and unchanged data it returns `stop`. The caller must enforce that result.

[Yang et al.](https://arxiv.org/abs/2405.15793) studied how the interface an agent uses affects software engineering tasks. We tested one narrow prediction here. Would the same candidate skill with an explicit target fix more headings than the candidate alone? We also checked for regressions in the export task. Neither task is hidden.

The [review command](../../skills/forkwing/references/toolkit.md#keep-the-review-local) can check the committed Python source separately. With `python_syntax` enabled and `python_keep` set to `{"orders.py":["app"]}`, an invalid module or missing definition blocks approval. The check runs after editing. It cannot prevent an editor from writing a file. Work in a disposable checkout, inspect the diff and run the external tests before accepting anything.

## Results

On 22 December 2026, 5 of 16 sessions delivered an accepted edit, all on the heading. The 112 model calls reported 637,857 tokens. Each setup ran once per model and task.

- **4B typo.** Only Guided fixed the heading. It spent 878 more tokens and 3.02 more seconds than Compact. The hint did not prevent repeated file searches on the export.
- **2B typo.** All four setups fixed it. Native used the fewest tokens. Guided added 181 tokens over Compact.
- **CSV.** None of eight runs delivered the feature. Both malformed 4B fragments were blocked by the syntax check despite a successful host exit. The native 2B module parsed but failed every application check. All 2B export sessions reached 12 calls and exited with an error.
- **Scope.** The guided 2B export also left an unexpected top-level entry called `static`. Only the directory listing and `orders.py` were retained, so its contents are unknown. The scorer rejects extra top-level entries and nonzero exits. It cannot certify the contents of other directories.

Shorter instructions did not reliably reduce total token use. Keep the file hint opt-in. The guided run supplied the file path before work began. Its success on one additional heading does not demonstrate a general improvement.

| Model | Task | Setup | Checks | Module | Host exit | Calls | Tokens | Seconds |
|---|---|---|---|---|---:|---:|---:|---:|
| 4B | csv | native | 1/4 | unchanged | 0 | 5 | 21,830 | 36.18 |
| 4B | csv | original | Load failed | blocked | 0 | 5 | 27,443 | 41.64 |
| 4B | csv | compact | Load failed | blocked | 0 | 5 | 26,965 | 36.20 |
| 4B | csv | guided | 1/4 | unchanged | 0 | 5 | 22,261 | 21.45 |
| 4B | typo | native | 1/2 | unchanged | 0 | 5 | 19,852 | 18.92 |
| 4B | typo | original | 1/2 | unchanged | 0 | 5 | 22,264 | 21.25 |
| 4B | typo | compact | 1/2 | unchanged | 0 | 5 | 21,904 | 20.57 |
| 4B | typo | guided | 2/2 | parsed | 0 | 5 | 22,782 | 23.59 |
| 2B | csv | native | 0/4 | parsed | 1 | 12 | 72,470 | 49.08 |
| 2B | csv | original | 1/4 | unchanged | 1 | 12 | 80,016 | 49.93 |
| 2B | csv | compact | 1/4 | unchanged | 1 | 12 | 87,077 | 46.76 |
| 2B | csv | guided | 1/4 | unchanged | 1 | 12 | 87,146 | 47.46 |
| 2B | typo | native | 2/2 | parsed | 0 | 6 | 28,709 | 32.43 |
| 2B | typo | original | 2/2 | parsed | 0 | 6 | 32,287 | 34.05 |
| 2B | typo | compact | 2/2 | parsed | 0 | 6 | 32,335 | 34.56 |
| 2B | typo | guided | 2/2 | parsed | 0 | 6 | 32,516 | 34.18 |

Module reports the separate commit check. Unchanged means no diff. Parsed means the syntax and required `app` definition passed. Blocked means the module failed the check. It is never a substitute for application checks. The `4b` and `2b` prefixes in the data identify model families as well as sizes. No inference about size alone is possible.

## Cost of finding a file

For the single unchanged 530-byte fixture, 101 calls to `focus` in the same interpreter took 0.14 ms median and 0.19 ms p95 to recommend a read. Passing the previous key took 0.15 ms median and 0.18 ms p95 to stop. Across 21 fresh Python CLI calls each, the medians were 48.56 and 48.99 ms and p95 was 50.86 and 50.54 ms. These timings include a warm filesystem and concurrent local work. They exclude model latency. To repeat, run the [focus request](../../skills/forkwing/references/repository.md#find-a-file-when-search-stalls) in `bench/demo/base` with only `orders.py` in paths. Time each call with `time.perf_counter_ns` and use nearest-rank p95.

## Interpretation

The native and original runs used the same prompts in new sessions. Compact uses the [candidate skill](https://github.com/redcode9/Forkwing/tree/5ebe12cdf30f9cec05915dd93003a17685ccb7284bedc2986700189602523468/skills/forkwing) and changes several instructions together. Guided adds only a generated file hint to Compact. The experiment runner supplies the hint before the first turn using `Ordres` or `REMOTE_USER` from the request and all top-level Python paths in this one-file fixture. This is assisted file selection. We did not measure automatic recovery after a failed search. A separate test renames the module and adds an unrelated file, then adds a second match and checks that the helper declines to choose.

We inspected each saved candidate before running [the scorer](../../bench/demo/score_pair.py) in a separate read-only sandbox. For the typo, both application checks must pass and the exact heading change must be the entire diff. For the export, require all four application tests, including the direct request. A syntax check alone cannot certify correct behavior. A model session that exits with an error remains a failed session regardless of its partial output.

## Reproduce

Follow the [original setup](local-pair.md#replay-locally), including extraction of the previous skill. Use the same Qwen3 4B Instruct 2507 weights and put the [Qwen3.5 2B Q4_K_M weights](https://huggingface.co/unsloth/Qwen3.5-2B-GGUF/blob/f6d5376be1edb4d416d56da11e5397a961aca8ae/Qwen3.5-2B-Q4_K_M.gguf) in `out/trials/small.gguf`. The [runner](../../bench/demo/context_pairs.py) checks both skill trees and the selected model by digest. Use these commands from the measured checkout on macOS arm64 with Python 3.11.

```sh
python3.11 -m bench.demo.context_pairs 4b baseline out/context
python3.11 -m bench.demo.context_pairs 2b baseline out/context
python3.11 -m bench.demo.context_pairs 4b guided out/context
python3.11 -m bench.demo.context_pairs 4b compact out/context
python3.11 -m bench.demo.context_pairs 2b compact out/context
python3.11 -m bench.demo.context_pairs 2b guided out/context
```

Each baseline runs native CSV, original CSV, original typo, native typo. Other commands run CSV then typo. For each file, review the source first. For example, after inspecting the guided heading candidate, run

```sh
python3.11 -m bench.demo.score_pair typo --reviewed out/context/4b-guided/typo-fw.py
```

OpenCode 1.19.6, llama.cpp b13599, zero temperature, seed 1081, a 16,384-token window and at most 1,600 generated tokens per call were fixed. We allowed up to 12 model calls and 180 host seconds per attempt. All sessions began at `3752012087df3ebcb589a3f74c430e63770c0c62` with file tools only. OpenCode received the skill as explicit [project instructions](https://opencode.ai/docs/rules/). Shell commands and delegation were disabled in both arms. The intervention cannot establish how an unrestricted host would perform.

Seconds span host launch to exit. They exclude setup, hint generation, model loading and external scoring. Other activity on the machine can affect timings. Tokens sum prompt and generated counts from every returned model call, including repeated context and auxiliary calls. They do not measure uncached computation or billing. There is one attempt per cell. Compare within each model, avoid significance claims and exclude these examples from any competitive study.
