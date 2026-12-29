# Synthetic context exchange pilot

Five methods read the same three committed fixtures. Full batches provide the baseline. Sending every hash is a negative control. The other arms use reusable_hashes, 512-byte windows and direct Python import suggestions. The [fixture source](../../bench/context_study.py) includes an unrelated file in the static case and a dynamic plugin import. Each method starts with an empty application cache. Its warm pass reuses its own cold cache without edits.

Fixed required paths and a task-specific syntax tree assertion check retrieved content before and after follow-ups. No source is executed. A missed contract triggers a follow-up read from the known fixture inventory. Real users must identify omissions independently. The warm window control reuses assembled files only because the fixture stays frozen. A matching first window alone cannot validate a whole file.

Every call counts the JSON request and response, including discovery, windows and follow-ups. Token counts use tiktoken 0.14.0 with o200k_base, encoding each message separately. Timings include helper execution, serialization and token counting. There is no model inference, chat framing or network latency. This is a single macOS arm64 run on Python 3.11.

Run `python3.11 -m unittest tests.unit.test_context_study` for offline regression checks. For the optional token replay, install tiktoken==0.14.0 in a disposable Python 3.11 environment and run `python -m bench.context_study` at the repository root. The first tokenizer use may download the vocabulary. The replay emits calls, follow-ups, missed paths, failed checks, bytes, tokens and milliseconds for each row.

| Fixture | Method | Cold tokens / calls | Warm tokens / calls | Initial failed assertions (cold / warm) | Final failed assertions |
|---|---|---:|---:|---:|---:|
| Tiny | Full | 72 / 1 | 72 / 1 | 0 / 0 | 0 |
| Tiny | All hashes | 72 / 1 | 113 / 1 | 0 / 0 | 0 |
| Tiny | Selective hashes | 72 / 1 | 72 / 1 | 0 / 0 | 0 |
| Tiny | Windows | 116 / 1 | 148 / 1 | 0 / 0 | 0 |
| Tiny | Dependencies | 87 / 2 | 87 / 2 | 0 / 0 | 0 |
| Dynamic | Full | 149 / 1 | 149 / 1 | 0 / 0 | 0 |
| Dynamic | All hashes | 149 / 1 | 205 / 1 | 0 / 0 | 0 |
| Dynamic | Selective hashes | 149 / 1 | 149 / 1 | 0 / 0 | 0 |
| Dynamic | Windows | 256 / 2 | 304 / 2 | 0 / 0 | 0 |
| Dynamic | Dependencies | 173 / 3 | 94 / 2 | 1 / 0 | 0 |
| Static | Full | 797 / 1 | 797 / 1 | 0 / 0 | 0 |
| Static | All hashes | 797 / 1 | 296 / 1 | 0 / 0 | 0 |
| Static | Selective hashes | 797 / 1 | 239 / 1 | 0 / 0 | 0 |
| Static | Windows | 1780 / 8 | 431 / 3 | 0 / 0 | 0 |
| Static | Dependencies | 158 / 2 | 158 / 2 | 0 / 0 | 0 |

The dynamic cold dependency pass needs one follow-up to fetch `plugin.py`. The static cold window pass needs five continuation calls to reconstruct the long unrelated file. Warm dependencies retain the plugin retrieved in the cold follow-up. In this run static cold passes took 1.092 ms full, 0.586 ms all hashes, 0.461 ms selective hashes, 295.770 ms windows and 1.059 ms dependencies. Warm passes took 0.591, 0.410, 0.370, 110.319 and 0.779 ms respectively. Window times include Git subprocesses and vary by machine. The first cold full pass includes tokenizer initialization, so these timings are not controlled latency comparisons. Hash and window keys vary across environments, so exact token counts can vary.

The negative control shows that hash metadata can cost more on tiny files. The adaptive selector avoids it here. The static selector benefits from skipping the unrelated file, while the dynamic case demonstrates a missed dependency. These three fixtures do not establish general model quality, production performance, or hidden-test outcomes.
