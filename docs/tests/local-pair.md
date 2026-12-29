# What happened when we asked a local model to edit orders.py?

[68-second side-by-side replay](../assets/local-pair.mp4) · [Per-call records](../assets/local-pair.jsonl) · [Both prompts and the starting file](../../bench/demo/README.md#requests) · [Runner](../../bench/demo/local_pair.py)

On 22 December 2026 we ran OpenCode 1.19.6 twice per public task with Qwen3 4B Instruct 2507 on macOS arm64. We expected the skill to help the model preserve the dashboard while adding the export and to keep the typo fix small. Both first pairs failed. The export request with Forkwing left the app unable to start. The model spent more reported tokens with the skill on both tasks.

| Run ID | Host seconds | Prompt + generated tokens | External result |
|---|---:|---:|---|
| csv-native | 25.66 | 21,161 + 255 | No change. 1/4 checks passed. Both CSV requests returned 404. |
| csv-fw | 35.70 | 26,820 + 455 | A fragment replaced the module. IndentationError on line 1 prevented all four checks. |
| typo-fw | 21.30 | 22,166 + 98 | No change. 1/2 checks passed. |
| typo-native | 19.20 | 19,754 + 98 | No change. 1/2 checks passed. |

The [external scorer](../../bench/demo/check.py) ran separately in the [read-only Python sandbox](../../bench/isolated.py) after diff review. Only the unchanged file preserved the original page. All four hosts returned exit code zero. A completed session did not establish a working change. Each typo run requested three file searches and no edits.

The video reconstructs tool requests from the first pairs in order, then shows the separate filename follow-up. It accelerates both clocks equally by 3×, holds prompts and final checks for reading and shows a shortened diff excerpt. Timestamps indicate when the proxy received a full response. Tool requests alone do not prove execution. The files and external checks establish the outcomes. No screen recording or model transcript is included.

## Exploratory follow-ups

After seeing the failures we changed one input per experiment. These runs cannot replace the original pairs.

1. Append a request for targeted edits instead of writing fragments to the temporary skill. In `csv-focused` the model still requested a write, removed the imports and data, and produced a syntax error on line 10. The host took 32.56 seconds and reported 23,796 prompt and 478 generated tokens. In `typo-focused` it made no edit in 21.65 seconds with 22,254 prompt and 98 generated tokens. The heading check failed. We left the distributed skill unchanged.
2. Prefix the original typo prompt in both arms with `File: orders.py. ` and restore the original skill. The agent with Forkwing read the file and changed only the heading (`named-fw`, 2/2 checks, 23.37 seconds, 17,370 prompt + 165 generated tokens). The native agent read it but left it unchanged (`named-native`, 1/2 checks, 18.21 seconds, 10,298 + 68 tokens). This single success used 7,169 more reported tokens and took 5.16 seconds longer.

## What the experiment measures

Use the [project revision](https://github.com/redcode9/Forkwing/tree/1c8bba13a38850cc0a5a40ab6b85b5017b83f2c4b84ccd6fad2eb900c093ce78) for the tested skill and the runner in this checkout. Every fresh Git project began at `3752012087df3ebcb589a3f74c430e63770c0c62`. The inputs were the same within each pair. The treatment copied the project skill and explicitly loaded SKILL.md through OpenCode instructions. The proxy observed the body marker on every tool-enabled treatment request and on none of the corresponding native requests. This tests explicit inclusion. [Scripted controls](../older/activation-controls.md) separately test skill tool delivery.

Both arms exposed edit, glob, grep, read, skill, todowrite and write. The sandbox restricted writes and outbound access. Neither arm had shell, external web tools or delegation. The model could not run the requested tests itself. These are restricted local runs. They cannot answer how unrestricted agents perform or which workflow is better. The public tasks are excluded from the five-arm pilot and confirmation.

The proxy counted llama.cpp prompt and completion tokens across all returned calls, including auxiliary requests and repeated context. These sums do not measure uncached computation or billing. Each clock spans host launch through exit after model server readiness. It includes initial prompt evaluation, tool work and buffered responses. Other machine activity, caches and run order can affect this single observation per condition. No confidence interval, speedup or general cost conclusion is warranted.

## Replay locally

Use a disposable macOS arm64 environment with Python 3.11, Git and ripgrep. Start from the repository root. Download and verify the pinned artifacts using trusted sources. Keep them outside version control.

- Extract [llama.cpp b13599 for macOS arm64](https://github.com/ggml-org/llama.cpp/releases/download/b13599/llama-b13599-bin-macos-arm64.tar.gz) into `out/trials`. Archive SHA-256 is `11b2bbb473f24cc1a78e45b7545a5bb7767e48c45560ddbedb0e5028a7423805`.
- Save [Q4_K_M weights](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/blob/a06e946bb6b655725eafa393f4a9745d460374c9/Qwen3-4B-Instruct-2507-Q4_K_M.gguf) as `out/trials/qwen.gguf` (2.50 GB).
- Extract [opencode-darwin-arm64 1.19.6](https://www.npmjs.com/package/opencode-darwin-arm64/v/1.19.6) into `out/host-tools` with its package directory. The runner checks executable, model, input and skill hashes.

```sh
mkdir -p out/trials/original
git archive 1c8bba13a38850cc0a5a40ab6b85b5017b83f2c4b84ccd6fad2eb900c093ce78 skills/forkwing | tar xf - -C out/trials/original
python3.11 -m bench.demo.local_pair out/first-pairs
python3.11 -m bench.demo.local_pair out/edit-instruction --focused-edit
python3.11 -m bench.demo.local_pair out/filename --named-file
```

The first local_pair command starts two setup sessions asking only for OK. Both passed before the original pairs, with no excluded coding runs. Each run starts a new local server with 16,384 context, seed 1081, temperature zero, up to 1,600 generated tokens per call, 12 calls and 180 host seconds. The replay adds checks for unexpected tools and activation before forwarding. The original run checked these records after collection. Missing activation or usage stops the replay and marks the record incomplete. A failed coding check alone never stops its pair. A seed cannot guarantee identical output.

Review each saved candidate before running checks. Copy only its source into a fresh isolated directory as `orders.py` and follow the [scoring instructions](../../bench/demo/README.md#check-the-scorer). The sanitized records retain timestamps, tool names, counts, candidate hashes and whether tools were offered. They omit prompts, responses, local paths and secrets.
