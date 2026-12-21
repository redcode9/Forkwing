# Local validation · 1.0.0-rc.1 · 2026-12-21

Environment: macOS, Python 3.11.18 in a fresh virtual environment without pip,
Git 2.54.0 and Node 24.18.0. The portable helper runs without Node.
All fixture repositories were temporary.
No provider credentials or paid campaigns were required.

## Native exercise

This was a real development task on a synthetic repository. The lead used
repository.context to inspect orders.py, which returned all orders for every caller.
The lead prepared independent copies of the same Git base, generated two handoffs and
used the current session's native tools to dispatch a Terra 6.1 builder and a Luna 6
read-only explorer. These are requested worker models. The runtime provided no
independent per-turn identity or complete usage evidence. The helper never contacted a model.

The builder edited one file. The explorer supplied edge cases using only the contract.
The lead kept exact matching for padded nonblank strings, since the contract required
rejecting blank callers and did not authorize trimming identifiers. The first builder
message used changed_relative_paths instead of changed. A response-only correction
supplied the required key. The current handoff now lists exact keys by default.
A regression test rejects the old spelling. The revised wording has not been evaluated
in a second model run.

Run.submit and Run.integrate checked the revision and scope and applied the text
replacement to the lead copy. The external check failed on the original blank caller,
then passed ten assertions on the integrated copy, including missing keys, non-string
callers, exact matches, order and absence of mutation. Git diff --check passed.
The checks were repeated in the clean Python environment. See out/exercise.json.
This single example supports workflow feasibility only.

## Local reproduction

From the repository root, with Node 24 on PATH, use a temporary virtual environment.

```sh
work=$(mktemp -d)
python3.11 -m venv --without-pip "$work/env"
export PATH="$work/env/bin:$PATH"
python -m unittest discover -s tests -v
python bench/lab.py
python bench/compact.py
python bench/latency.py
python bench/repository.py
python bench/runner.py --manifest bench/manifests/smoke.json --offline
python bench/report.py --input out/smoke --output out/report
python bench/report.py --input out/smoke --output "$work/report"
diff -r out/report "$work/report"
python bench/compare.py --dry-run > out/comparison.json
python bench/package_skill.py
```

With a trusted local Codex installation run `python3.11 bench/discovery.py`.
This optional probe uses a temporary HOME and CODEX_HOME, initializes a local
App Server and calls skills/list before and after removing its own copy.
It creates no thread or model turn. It does not establish explicit invocation.

## Interpretation

The eight lab projects validate failing bases and passing reference fixes.
The older smoke runner replays scripted patches across three simulated arms.
The five-arm dry run schedules 120 entries. It contains no observations.
No comparative conclusion, token savings, quality gain or model ranking follows.
The separate three-arm pilot has 72 planned entries. The arm letters differ between
the legacy runner and five-arm comparison. Never merge those datasets.

## Historical RC measurements before packaging for GitHub

See [the public snapshot](results.md) for a separate, more recent benchmark run.

- 50 offline tests passed with no skips in 3.754 seconds. Reproduced reports were byte-identical.
- Minified full state to one guided handoff went from 1,558 to 860 UTF-8 bytes (44.8% smaller).
- Verbose synthetic test output went from 17,072 to 4,081 bytes (76.1% smaller).
- Median / p95 milliseconds for resolve were 0.122 / 0.188 in process and 38.751 / 43.451 via CLI.
- Median / p95 milliseconds for decide were 1.478 / 2.330 in process and 39.592 / 44.130 via CLI.
- One local repository scan returned 115 paths in 3.9 ms. The path count includes local output files.
- Two archive builds produced SHA-256 3fa79e35e52bab240ed6379140e3c8713e3a1ab7dac3c56422d1e17d69964331. The extracted archive passed resolve, decide, handoff and check-result in a temporary directory.
