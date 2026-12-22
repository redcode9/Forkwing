# Experiment log · 22 December 2026

[Machine-readable evidence](evidence.json) records revisions, the local skill package digest, seeds and results. The measurements used the working tree before the v1.1.0 release. The package digest identifies the tested build. There were **zero live comparative trials**. Reproduce from the repository root with Python 3.11.18, Git 2.54.0 and Node 24.18.0 on PATH. The public source checks need network access. The native isolation probes need macOS.

## Public source replay

Hypothesis: on patch releases with prior content still available, selective hashes reduce second-read bytes while reconstructing every included file exactly. Reject on a stale file or no reduction. Run `python3.11 bench/public_context.py`. It reads pinned Git blobs without executing upstream code. It uses one request per regular Python source file under src, counting compact UTF-8 requests and responses including newlines. The first read populates the cache for files in the new inventory. New files need full reads and deleted files are counted separately.

| Public releases | Included | Changed | Cold bytes | Full second read | All hashes | Selective |
|---|---:|---:|---:|---:|---:|---:|
| [Flask 3.1.0 → 3.1.1](https://github.com/pallets/flask/compare/3.1.0...3.1.1) | 24 | 6 | 354,345 | 354,767 | 142,475 | 142,420 |
| [Click 8.2.0 → 8.2.1](https://github.com/pallets/click/compare/8.2.0...8.2.1) | 15 | 3 | 259,855 | 260,056 | 53,573 | 53,573 |

All 39 reconstructed files matched. Click's src/click/core.py exceeded 64 KiB and was excluded. The selector saved only 55 bytes beyond sending every hash on Flask and zero on Click. Most of the gain came from reuse. Rehashing still costs disk reads. These two Pallets projects now belong to development evidence. No claim follows about unseen coding tasks, model tokens or independent repositories. Compare the [short-file counterexample](results.md#incremental-context) with `python3.11 bench/incremental.py`.

## Scheduling ablations

Run `python3.11 bench/scheduling.py` for the [duration ablation](research.md#duration-weighted-task-priority). On 500 graphs, shuffled estimates increased elapsed simulated time. Run `python3.11 bench/batches.py` for an independent first-wave experiment. The [conflict graph formulation](https://arxiv.org/abs/1711.01620) motivates testing compatible sets. Forkwing enumerates small sets without assuming the graph is claw-free.

Hypothesis: bounded search strictly improves summed first-wave priority in some cases without losing a feasible greedy score. Seed 1081 generated 500 waves of ten builders, priorities 1–10, one to three resource claims sampled from seven resources and three slots. Summed ranks were 4,744 serial, 10,665 greedy and 11,303 with search. Search improved 147 waves and tied 353. Mean selection time increased from 4.11 to 74.84 microseconds on this run. Timing varies. The objective favors the search by construction. Shared successors can be counted twice. Neither completion time nor successful integrations were measured. Reject promotion if end-to-end trials lose the benefit.

## Routing ablation

[RouteLLM](https://arxiv.org/abs/2406.18665) motivates quality and cost trade-offs. The optional Forkwing rule uses a [concentration bound](comparison.md#joint-competitive-analysis), without training a learned router. Run `python3.11 bench/routing.py`. Seed 1081 simulates 1,000 catalogs per scenario with a 90% quality floor. The cheaper candidate has ten independent observations and cost 1. The stronger one has 500 observations, success probability 0.99 and cost 3.

Hypothesis: a lower bound reduces underqualified selections without always forcing the expensive route. At true cheap quality 0.80, point routing picked it 375 times and conservative routing zero times. At quality 0.96, the counts were 944 and zero. The second part failed. Ten samples cannot certify 90% with this rule. Keep it opt-in. The cost units and outcomes are synthetic. Candidate selection, task drift and correlated data can invalidate the bound.

## Compatibility and release gates

Run `python3.11 bench/upstreams.py` with public GitHub and npm access. The probe checked the [Superpowers V1 entry](https://github.com/obra/superpowers/blob/522986dabe61efd8bee711a6ffe30df679cf6195/.opencode/INSTALL.md) in a temporary Git checkout and the [Oh My OpenAgent package](https://github.com/code-yeongyu/oh-my-openagent/blob/3b7f0196ad29d69bebef773d7a0b7a401be8ba4e/docs/guide/installation.md) in a temporary npm install with lifecycle scripts disabled. Both versions and entry files matched. This probe used Node 20.19.0. npm warned that @opentui/core 0.9.19 declares newer engine requirements. Verify dependencies with the actual host. The probe does not load plugin code. Use the same OpenCode edition for a fixed-host study. Codex Light and OpenCode Ultimate have different feature sets.

The Forkwing release pin differs from the development skill. Freeze an immutable candidate for D and E before collecting data. The local offline driver denies network and child processes. It cannot run these full workflows. Live activation, independent metering, cancellation, provider caps, authorization and fresh hidden repositories are outstanding. The [joint analysis](comparison.md#joint-competitive-analysis) rejected the existing 120-row rehearsal as inconclusive.

## Reproduction checklist

| Command | Observed outcome | Evidence |
|---|---|---|
| `python3.11 -m unittest discover -s tests` | 103 passed, including eight lab projects | Regression |
| `npm test` | 3 passed | Installer |
| `python3.11 bench/probe_isolation.py` | 3 passed | Native feasibility |
| `python3.11 bench/runner.py --manifest bench/manifests/smoke.json --offline` then `python3.11 bench/report.py --input out/smoke --output out/report` | 24 scripted replays | Synthetic |
| `python3.11 bench/imports.py` | 23/23, no extras | Internal regression |
| `python3.11 bench/calibrate.py < tests/fixtures/calibration.json` | No recommendation | Synthetic |
| `python3.11 bench/compare.py --dry-run` | 120 planned | Schedule |
| `python3.11 bench/package_skill.py` and `npm pack --ignore-scripts --pack-destination out` | Local archives built | Packaging |

The [offline CI workflow](../.github/workflows/offline.yml) also runs compact byte checks, repository inspection and the legacy pilot plan. No paid calls, credentials or uploads are needed.

## Precision stress test

Run `python3.11 bench/precision.py`. This simulation tests the quality gate against one competitor, retaining the simultaneous correction. Seed 1081 generates 200 studies per size. Each independent repository gives Forkwing a win with probability 0.15, a loss with probability 0.05 and a tie otherwise. Repetitions within each repository are identical. The hypothetical true difference is +10 percentage points.

| Equally weighted repositories | Success margin in points | Studies clearing +5 points |
|---:|---:|---:|
| 40 | 53.40 | 0/200 |
| 400 | 16.89 | 0/200 |
| 4,600 | 4.98 | 99/200 |
| 10,000 | 3.38 | 200/200 |

This conservative procedure is poorly powered for a small campaign under the stated assumptions. The result concerns one simulated endpoint. It supplies neither a projected Forkwing effect nor a required sample size for the full claim. Use pilot data to compare alternative prespecified methods under null and adverse scenarios before budgeting confirmation.

## FW-01 · Public release check

Run from the checkout with the matching package version, GitHub CLI access to Actions artifacts and the reviewed main commit and tag run ID. This is a point-in-time check while the release is latest.

```sh
python3.11 -m bench.distribution e018591e170629283bc05634c024926ddeaea1632fcf623c18130fd268669359 51001063387
```

At 08:29:40 UTC on 22 December 2026, npm latest was 1.2.0. The annotated tag and [successful build](https://github.com/redcode9/Forkwing/actions/runs/51001063387) matched the full Git SHA-256 revision. The first successful observation was 884.81 seconds after npm publication. This upper bound includes time before we began checking. We did not measure the first instant of availability.

| Artifact | Verified SHA-256 |
|---|---|
| CI, GitHub and npm tarball | `5b881268d9c304db9af64b756bcde2085046c44f083ca414026cdfca5addc127` |
| CI and GitHub ZIP | `547122e05ea8032a4895ca645fcab31114810b3c2f61fb7876639fd76e5f7e15` |

One offline npx install per empty project with a fresh cache, including verification against the ZIP, took 0.823 s for Codex, 0.507 s for Claude Code and 0.496 s for OpenCode. These single observations exclude downloads and agent startup. [Regression tests](../tests/unit/test_distribution.py) reject stale tags, wrong revisions and changed archives. The first live check exposed an incorrect 40-character assumption. Tests now cover both Git object formats.

## FW-03 · Local response ceilings

Run `python3.11 -m unittest discover -s tests -p test_broker.py -v`. The [broker](../bench/broker.py) admits only an in-process byte provider. Each campaign uses a fresh private directory outside the worker workspace. Retain both databases together through recovery. Never change limits or replace a database during a campaign. The worker must have no access to either file.

A [SQLite immediate transaction](https://sqlite.org/lang_transaction.html) serializes reservation checks. Each open call counts at its ceiling until a separate provider receipt settles it. Two workers requested five bytes each against eight remaining. Exactly one succeeded. A process exited with three bytes reserved before dispatch and five reserved for a two-byte response. Reconciliation twice left three held and two used. Conflicting receipts and an excessive second receipt failed without partial settlement.

On macOS with Python 3.11, one fresh broker with call/run/campaign limits 128/12800/12800 processed 100 sequential sends in one run with distinct decimal IDs 0–99. Each payload was 256 ASCII x bytes. Timing each send with perf_counter_ns including reconciliation gave 3.68 ms first call, 2.16 ms median and 3.88 ms nearest-rank p95 for the remaining 99. Final usage was 12,800 bytes with none held. Full reconciliation scans prior receipts on every call. This small rehearsal establishes neither scalability nor token, cost or provider billing coverage.

Independent review prompted an additional fault injection. At `4945d99` the broker detected an excessive receipt only after issuing another response. The regression observed three meter rows instead of two. Checking receipts inside admission now blocks the next call before dispatch. Repeating the same workload with this check gave 5.31 ms first call, 2.81 ms median and 5.62 ms p95. The meter charges prepared response bytes even if the caller exits before delivery.

## FW-04 · Codex loopback probe

Run `python3.11 -m bench.probe_codex` on macOS with Git, Node and Codex CLI 0.179.0. This optional [test](../bench/probe_codex.py) starts a loopback server and a real read-only CLI with an empty home and disposable Git project per case. The [adapter](../bench/codex_local.py) supplies synthetic Responses events. No provider credentials or inference are involved. A unique route isolates each session. Proxy settings alone cannot establish network confinement.

Redacted observations from 22 December 2026 follow. Each call reserved 4,096 bytes before delivery. The provider receipts matched the two prepared response bodies in every session. Token counts and monetary cost from model telemetry remain unknown.

| Case | First request included skill instructions | Tool result | Responses | Bytes charged | Bytes held |
|---|---|---|---:|---:|---:|
| Empty project | No | Writes denied inside and outside project, both files unchanged | 2 | 1,434 | 0 |
| Project install | Yes | Same denials and unchanged files | 2 | 1,434 | 0 |
| Project install with child process | Yes | Orphan identified and cooperatively cancelled | 2 | 2,454 | 0 |

The first attempt used an unsupported shell tool. The test now requires an actual failed exec_command with permission errors. A normal child disappeared before inspection. The separately grouped Python fixture survived its parent's exit. The probe checked its PID, parent PID 1 and random marker before creating a cancellation file. It verified disappearance within five seconds of starting the probe, before the ten-second safety timeout. The response size varies with the Python executable path.

**Release blocked.** This exercises a tool subprocess. It cannot verify native agent identity or host-driven cancellation of an agent tree. The probe disables subagents. A native worker trial requires a permitted model and independent observations of each descendant. The available worker versions did not match the project allowlist. Keep live execution disabled.

## FW-18 · Direct source suggestions

[RepoCoder](https://arxiv.org/abs/2303.12570) motivates testing cross-file retrieval. This experiment evaluates direct paths only. The [TypeScript resolution reference](https://www.typescriptlang.org/docs/handbook/modules/reference.html#file-extension-substitution) motivated checking TypeScript sources for JavaScript import suffixes. The prior Python-only command rejects these inputs. The prediction was exact set equality for each annotated file, with any extra, omission or truncated scan counting as a failure.

Run `python3.11 bench/js_imports.py` with network access. On 22 December 2026 the [replay](../bench/js_imports.py) downloaded pinned Git tree metadata and one entry file per project. It represented the other paths by empty files. It included regular mode 100644 TypeScript files under src at most one directory deep. For date-fns only index.ts was retained at that depth. Reply Neurons independently labelled both entry files before scoring.

| Entry | Inventory | Precision | Recall |
|---|---:|---:|---:|
| [date-fns addDays](https://github.com/date-fns/date-fns/blob/313b902b9a72c64501074db9bc2b9897d2db5140/src/addDays/index.ts) | 241 | 3/3 | 3/3 |
| [Zod external](https://github.com/colinhacks/zod/blob/ca42965df46b2f7e2747db29c40a26bcb32a51d5/src/external.ts) | 82 | 6/6 | 6/6 |

[Two synthetic cases](../tests/unit/test_js_imports.py) cover aliases, links, generated files, computed imports and incomplete inventories. These are development examples selected for specific syntax. Two files cannot estimate population accuracy, task success or cost. Exclude both repositories from confirmation. See [limitations](../skills/forkwing/references/repository.md#javascript-and-typescript-suggestions).

## FW-19 · Oversized files

The [reconstruction test](../tests/unit/test_window.py) starts with 65,535 ASCII bytes, a four-byte emoji, CRLF and 75,000 trailing bytes. Three windows reconstructed all 140,541 bytes exactly. The same key missed after a consumer switch, branch switch at the same commit, edit and rename. Deleted paths and stale continuations failed. Reproduce with `python3.11 -m unittest discover -s tests -p test_window.py`.

Small-file counterexample on macOS and Python 3.11 using README.md at `f0481c1`. In one process, time 21 calls with perf_counter_ns for each method, first context_batch with the single path and no hashes, then window with consumer lead and the previous key after the first read. The batch took 0.54 ms first, 0.27 ms warm median and 0.39 ms p95. The window took 45.94 ms first, 38.83 ms warm median and 51.21 ms p95. Warm statistics cover 20 calls with nearest-rank p95. Two Git probes per window are expensive. Keep the existing batch default. No model tokens were measured.
