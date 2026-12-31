# Run a local model on Colab or Kaggle

For the five-host relay comparison, use [the relay rules and commands](../../docs/tests/local-relay.md).

Only the orchestrator pushes a reviewed commit. First try spelling on all four hosts, plain and installed. This uncounted smoke test has 15 minutes including setup.

```sh
python3.11 -m bench.cloud plan --on colab
python3.11 -m bench.cloud push --on colab --suite smoke --commit HEAD
python3.11 -m bench.cloud status --on colab
python3.11 -m bench.cloud pull --on colab
```

Use `--on kaggle` for two T4s (default). Colab gets one free T4. The launcher uses `~/.local/bin/colab run` with its own session file and a fresh `forkwing-` name. It releases the machine on success or error. A refusal stops the run. No paid fallback, Drive or credentials on the machine. Keep the launcher open.

Kaggle uses `~/.cache/forkwing-bench/next/kaggle/kg` when present, else `~/.local/bin/kaggle` with `KAGGLE_USERNAME` or the probe account. It creates a private script and checks its name and privacy before collection. Both targets get the same [selected files](__main__.py) from `git archive`. The script checks the archive and each download against SHA-256 or npm SHA-512. System libraries, Python, Git and drivers come from the image.

## Inside the machine

[llama.cpp b13747](https://github.com/ggml-org/llama.cpp/releases/tag/b13747) listens on free loopback ports. Claude Code 2.1.355 uses Messages, Codex 0.180.0 uses Responses, OpenCode 2.7.0 and Pi 1.11.0 use Chat Completions. Each session gets its own relay, slot, folder, home and Linux user. Hosts use the local model and dummy keys. The kernel tries to block outside traffic by user and reports if it cannot. Loopback is shared. Keep the machine free of secrets.

The judge drops privileges and blocks sockets. Before counting it checks all five references and broken starts, the partial board repair and [20 wrong and 13 valid variants](../../tests/unit/test_every_task.py). Weak also checks its starts, references and a replay.

| Model and source | File | SHA-256 |
|---|---|---|
| [Ornith](https://huggingface.co/ornith-ai/Ornith-1.5-9B-GGUF/tree/main) | Ornith-1.5-9B-Q4_K_M.gguf | `70c112196e0b7023803c9762752e46d29e612a92c83f995bc3ba1ceb07e8fab6` |
| [Qwen4](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/main/UD-IQ2_M) | UD-IQ2_M/Qwen4-35B-A3B-UD-IQ2_M-00001-of-00002.gguf | `8d1e8959bfc6d8311ddb67caf71b3334fccff0d74550abccf89b92babd1327cd` |
| Qwen4, second part | UD-IQ2_M/Qwen4-35B-A3B-UD-IQ2_M-00002-of-00002.gguf | `419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4` |
| [Small](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/tree/main) | Qwen3-4B-Instruct-2507-Q4_K_M.gguf | `3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597` |

Ornith and Small use one server per card. Qwen4 needs one server across both Kaggle cards. Its two files total 26.61 GB. Fit still needs a live test.

The launcher prints the devices each server can see. It checks GPU memory with `nvidia-smi` before launch and once the server reports ready. If the increase is below 80% of the model file size or the reading fails, the run stops before calibration. For Qwen4 the check sums both cards and both files.

## Rules before counting

1. Measure 1, 2 and 4 requests per server (also 3 for triples), each writing 128 tokens. Keep all samples and failed capacities. Require 32,768 tokens per slot and **at least 8 output tokens/s on every request**. Among loads that fit whole groups, choose the largest sum of output rates. Ties take the smaller load. Stop if none fits.
2. Mac Ornith runs 00 through 08 took 444.4 s to read 89,495 new tokens and 1,653.8 s to write 36,775. Average `89495 / read_rate + 36775 / write_rate` over the chosen slots. Divide by 2098.2, multiply by 600 s for matrix or 400 s for weak and round up. Smoke also caps each wave to fit the deadline.
3. Draw the queue first with the original seeds (2212 and 2317). Clear slots. Run each pair or triple together on the same server, or give each side of a pair one idle card. Wait for the last finish before refilling. An early finish can free capacity for others.
4. Save the whole wave before starting. Write each finish to disk. Stop by 11 hours. Resume the same suite, model and commit with `push --resume` on either target. Recalibrate there. Each session keeps its machine, load, time limit and total read and write rates.
5. A host or measurement failure stops a counted run after the wave. Keep the failed attempt. On resume repeat the entire pair or triple once, in the same order. Score the second group even if it did worse. Both attempts stay in the log with the same `order` and different `index` values. An unresolved failure blocks a win. A measured timeout or an incomplete driver edit counts as a miss.
6. For the matrix, keep the [per-task solve rule](../../docs/tests/every-agent.md) and the 110% token cap. A win also needs more solves overall. Time and price never decide a cloud result. Weak keeps its solve thresholds. Finish round one, including retries, before starting round two. Withhold both weak verdicts while any retry remains.

## Results and limits

Under `~/.cache/forkwing-bench/data/next/kaggle`, open the printed folder. Status and pull use the latest machine for the suite and model. Colab streams records to this folder as it runs and discards private driver traces at shutdown.

Kaggle returns HTTP 400 for live logs. Both `push` and `pull` poll status every 30 seconds, waiting 90 seconds after a rate limit. Once the run ends, they fetch the output and check record hashes, order and the final reservation count. They use the final log only to recover missing records. Use `status` for a single check.

`pull` lists the rounds in each wave. If any wave mixed rounds, report solves and tokens only. Ignore any verdict in the raw records.

If the machine vanishes, a reservation may be missing even when every saved line is intact. Resume requires the full `records` log through that machine's final reservation count. If you cannot recover it, stop the comparison.

Check `events.jsonl` for calibration, network and verdicts and `runs.jsonl` for all attempts. Review smoke before counting. Of eight sessions, `connected` counts those with a local HTTP 200 reply. `solved` counts those that passed the task with a normal exit.

Use `--suite matrix` for [120 sessions](../../docs/tests/every-agent.md), adding `--model small` or `--model qwen` for another model. After merging the weak branch, `--suite weak` runs its 48 Ornith sessions with OpenCode 1.19.6 and the driver.

The same caller test runs alone and once per slot during each load. Compare `fixture_alone_s` and `fixture_s` for CPU contention. Raw wall times include shell work. Keep cloud results separate from laptop results. Claim no shell speedup, Mac speed, energy savings or developer preference. Linux tools, CPU sharing, caches and batching differ.

At 600 read and 32 write tokens/s per slot, allow 1.1 GPU hours for weak and 3.1 to 12.4 for the matrix. At 350 and 22, allow 9.2 to 18.4 for Qwen4. These estimates use full timeouts. Add setup, grading and restarts. Smoke allows 0.25 GPU hours on Colab or 0.5 on Kaggle. Model APIs cost $0. Check Kaggle's 30-hour weekly allowance.

Run `python3.11 -m unittest tests.unit.test_cloud` without a login or model.
