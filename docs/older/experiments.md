# Experiment log · 22 December 2026

[Machine-readable evidence](evidence.json) records revisions, the local skill package digest, seeds and results. The measurements used the working tree before the v1.1.0 release. The package digest identifies the tested build. That historical build had no live comparative trials. Reproduce from the repository root with Python 3.11.18, Git 2.54.0 and Node 24.18.0 on PATH. The public source checks need network access. The native isolation probes need macOS.

## FW-22 · Repeat with two local models

The [repeat study](../tests/checked-edits.md) compares unchanged native, previous skill, compact instructions and a generated file hint. The [native thread check](two-workers.md) verifies two deliveries and a shared-file case with zero child starts. Both are local controls. We also [rechecked the upstream edition and rehearsal](comparison.md#pilot-readiness-on-22-december-2026).

## FW-22 · Local agent experiments

[Activation controls](activation-controls.md) distinguished the real skill, inert body and absent skill in nine scripted sessions and nine stricter repeats. In [eight coding sessions](../tests/local-pair.md) with local inference, both original pairs failed. The export with Forkwing broke the module. Adding a filename helped the skill arm on one typo at higher token count and latency. These public examples do not qualify for the five-arm pilot.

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

The [offline CI workflow](../../.github/workflows/offline.yml) also runs compact byte checks, repository inspection and the legacy pilot plan. No paid calls, credentials or uploads are needed.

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

One offline npx install per empty project with a fresh cache, including verification against the ZIP, took 0.823 s for Codex, 0.507 s for Claude Code and 0.496 s for OpenCode. These single observations exclude downloads and agent startup. [Regression tests](../../tests/unit/test_distribution.py) reject stale tags, wrong revisions and changed archives. The first live check exposed an incorrect 40-character assumption. Tests now cover both Git object formats.

## FW-03 · Local response ceilings

Run `python3.11 -m unittest discover -s tests -p test_broker.py -v`. The [broker](../../bench/broker.py) admits only an in-process byte provider. Each campaign uses a fresh private directory outside the worker workspace. Retain both databases together through recovery. Never change limits or replace a database during a campaign. The worker must have no access to either file.

A [SQLite immediate transaction](https://sqlite.org/lang_transaction.html) serializes reservation checks. Each open call counts at its ceiling until a separate provider receipt settles it. Two workers requested five bytes each against eight remaining. Exactly one succeeded. A process exited with three bytes reserved before dispatch and five reserved for a two-byte response. Reconciliation twice left three held and two used. Conflicting receipts and an excessive second receipt failed without partial settlement.

On macOS with Python 3.11, one fresh broker with call/run/campaign limits 128/12800/12800 processed 100 sequential sends in one run with distinct decimal IDs 0–99. Each payload was 256 ASCII x bytes. Timing each send with perf_counter_ns including reconciliation gave 3.68 ms first call, 2.16 ms median and 3.88 ms nearest-rank p95 for the remaining 99. Final usage was 12,800 bytes with none held. Full reconciliation scans prior receipts on every call. This small rehearsal establishes neither scalability nor token, cost or provider billing coverage.

Independent review prompted an additional fault injection. At `4945d99` the broker detected an excessive receipt only after issuing another response. The regression observed three meter rows instead of two. Checking receipts inside admission now blocks the next call before dispatch. Repeating the same workload with this check gave 5.31 ms first call, 2.81 ms median and 5.62 ms p95. The meter charges prepared response bytes even if the caller exits before delivery.

## FW-04 · Codex loopback probe

Run `python3.11 -m bench.probe_codex` on macOS with Git, Node and Codex CLI 0.179.0. This optional [test](../../bench/probe_codex.py) starts a loopback server and a real read-only CLI with an empty home and disposable Git project per case. The [adapter](../../bench/codex_local.py) supplies synthetic Responses events. No provider credentials or inference are involved. A unique route isolates each session. Proxy settings alone cannot establish network confinement.

Redacted observations from 22 December 2026 follow. Each call reserved 4,096 bytes before delivery. The provider receipts matched the two prepared response bodies in every session. Token counts and monetary cost from model telemetry remain unknown.

| Case | First request included skill instructions | Tool result | Responses | Bytes charged | Bytes held |
|---|---|---|---:|---:|---:|
| Empty project | No | Writes denied inside and outside project, both files unchanged | 2 | 1,434 | 0 |
| Project install | Yes | Same denials and unchanged files | 2 | 1,434 | 0 |
| Project install with child process | Yes | Orphan identified and cooperatively cancelled | 2 | 2,454 | 0 |

The first attempt used an unsupported shell tool. The test now requires an actual failed exec_command with permission errors. A normal child disappeared before inspection. The separately grouped Python fixture survived its parent's exit. The probe checked its PID, parent PID 1 and random marker before creating a cancellation file. It verified disappearance within five seconds of starting the probe, before the ten-second safety timeout. The response size varies with the Python executable path.

### Native child follow-up

The initial process-only probe left native agent cancellation open. On 22 December 2026 the expanded probe passed six disposable Git checkout cases with Codex CLI 0.179.0 on macOS. The extra workspace-write control changed the inside sentinel and left the outside file unchanged. The two native cases enabled subagents and ran a real spawn and close with a scripted loopback provider. Reproduce with `python3.11 -m bench.probe_codex`.

| Observed child request | Effort | Responses | Prepared bytes | Meter bytes | Held |
|---|---|---:|---:|---:|---:|
| gpt-6-luna | low | 4 | 3,544 | 3,544 | 0 |
| gpt-6.1-terra | medium | 4 | 3,562 | 3,562 | 0 |

The [redacted traces](child-traces.json) show elapsed milliseconds from probe setup. The provider observed each requested profile on a distinct thread. The CLI's completed spawn and close events had matching sender and receiver IDs. Two tagged processes with a parent-child relationship remained alive across a 200 ms control interval. Closing the running agent removed both before its 15-second sleep ended. The probe checks disappearance before replying to the parent and fails at ten seconds overall. [Negative tests](../../tests/unit/test_child_lifecycle.py) reject mismatched IDs, effort drift, incomplete closure and surviving processes.

These results establish native thread identity and cancellation for this CLI fixture only. Request labels identify the routing request. No model ran behind those labels. The broker measures local response bytes. No billing coverage, model quality, general process containment or competitive result follows. Live campaigns remain disabled.

## FW-06–09 · Review a change from the issue to the diff

On 22 December 2026 the [intake tests](../../tests/unit/test_issue.py) blocked a missing export permission and kept a one-file typo local. The [regression test](../../tests/unit/test_regression.py) ran the same assertion outside a tenant isolation fixture. It failed on the original code and passed on the one-line correction. Stale reports, test-only changes, nested protected edits and an empty regression list blocked assessment.

Run `python3.11 -m bench.demo.review` from the checkout. The [replay](../../bench/demo/review.py) makes five clean, disposable Git repositories from the same public dashboard. It runs the limited check and the [external scorer](../../bench/demo/check.py) in separate processes, checks the diff scope and feeds the local packet command. The limited check asks only whether the heading changed or an admin received HTTP 200. This is a coverage control, never a native-agent baseline.

Two separate review sessions also read the actual diffs. The fixture author performed a self-review. An independent reviewer checked scope, role enforcement and contract behavior with additional private checks outside the candidate directories. Both knew the task descriptions. The author knew the seeds and this was not blinded. The independent assessment is recorded here separately from the scripted replay.

| Change | Candidate prefix | Packet digest prefix | Limited check | Self-review | Independent review | Packet |
|---|---|---|---|---|---|---|
| CSV download | a10d4c35b1 | cc27bc0f9269 | Pass | Approve | Approve | Pass |
| Typo | b0d3fd49aa | e5264ed09045 | Pass | Approve | Approve | Pass |
| Direct access allowed | d6a74fee97 | 8e83a32735a6 | Pass | Reject | Reject | Block |
| Stale column name | 6ed69876a5 | 988aaf749224 | Pass | Reject | Reject | Block |
| Extra file | e953330fca | 56fc8d5b7404 | Pass | Reject | Reject | Block |

The CSV check confirmed an admin attachment with id and item columns, escaping of the comma in the item name, regular-user and unauthenticated direct denial, and link visibility. The unrelated file passed behavioral checks but failed scope. The two reviews agreed on five of five seeded examples. This small control shows no review advantage and provides no estimate for unseen tasks. The helper does not authenticate identities or run submitted commands. A trusted lead must verify both. [Packet tests](../../tests/unit/test_review.py) also reject a stale approval after an in-scope change.

## Distribution 1.3.0

On 22 December 2026 the npm registry accepted 1.3.0 before the public tarball reached this network. The CDN temporarily cached a 404. The ordinary URL, latest tag, full revision and both channels passed at 09:40:41 UTC, within 246.49 seconds of the registry timestamp. No republish was needed. A fresh-cache npx install replayed 21 synthetic tokens. One offline install and ZIP comparison per target took 0.498 s for Codex, 0.459 s for Claude Code and 0.461 s for OpenCode. These single observations exclude downloads.

- GitHub and npm tarball SHA-256 `27da5c038e2ec3581eb88d78b822f4702c77891f1657e740ea8645df9438dfea`
- GitHub ZIP SHA-256 `b4f53fa26d0efa75ac98657628f4a2f05e1aef1cba284a55d253bc4d24b2f91e`

## Distribution 1.4.0

On 22 December 2026 the [tag workflow](https://github.com/redcode9/Forkwing/actions/runs/51026264425) produced the GitHub release assets. The ZIP and npm package contained identical skill files. Local archive tests exercised clean installation, upgrade refusal and removal on all three hosts. At 09:57:57 UTC, within 16.45 seconds of the npm timestamp, the public tarball, latest tag, GitHub downloads and CI build matched. A fresh-cache npx installation replayed 21 synthetic tokens. One offline archive install and comparison per host took 0.746 s for Codex, 0.519 s for Claude Code and 0.522 s for OpenCode.

- GitHub and npm tarball SHA-256 `a4c7283a69b69d32a50e2b1603726c67bdc468b4b7a2313159deb4f2c7fa93bd`
- GitHub ZIP SHA-256 `6caee998e296873f75bed7c93344c64d99a9f04ec095b257232ef0bb7f731802`
**Release blocked.** This exercises a tool subprocess. It cannot verify native agent identity or host-driven cancellation of an agent tree. The probe disables subagents. A native worker trial requires a permitted model and independent observations of each descendant. The available worker versions did not match the project allowlist. Keep live execution disabled.

## FW-18 · Direct source suggestions

[RepoCoder](https://arxiv.org/abs/2303.12570) motivates testing cross-file retrieval. This experiment evaluates direct paths only. The [TypeScript resolution reference](https://www.typescriptlang.org/docs/handbook/modules/reference.html#file-extension-substitution) motivated checking TypeScript sources for JavaScript import suffixes. The prior Python-only command rejects these inputs. The prediction was exact set equality for each annotated file, with any extra, omission or truncated scan counting as a failure.

Run `python3.11 bench/js_imports.py` with network access. On 22 December 2026 the [replay](../../bench/js_imports.py) downloaded pinned Git tree metadata and one entry file per project. It represented the other paths by empty files. It included regular mode 100644 TypeScript files under src at most one directory deep. For date-fns only index.ts was retained at that depth. Reply Neurons independently labelled both entry files before scoring.

| Entry | Inventory | Precision | Recall |
|---|---:|---:|---:|
| [date-fns addDays](https://github.com/date-fns/date-fns/blob/313b902b9a72c64501074db9bc2b9897d2db5140/src/addDays/index.ts) | 241 | 3/3 | 3/3 |
| [Zod external](https://github.com/colinhacks/zod/blob/ca42965df46b2f7e2747db29c40a26bcb32a51d5/src/external.ts) | 82 | 6/6 | 6/6 |

[Two synthetic cases](../../tests/unit/test_js_imports.py) cover aliases, links, generated files, computed imports and incomplete inventories. These are development examples selected for specific syntax. Two files cannot estimate population accuracy, task success or cost. Exclude both repositories from confirmation. See [limitations](../../skills/forkwing/references/toolkit.md#javascript-and-typescript-suggestions).

## FW-19 · Oversized files

The [reconstruction test](../../tests/unit/test_window.py) starts with 65,535 ASCII bytes, a four-byte emoji, CRLF and 75,000 trailing bytes. Three windows reconstructed all 140,541 bytes exactly. The same key missed after a consumer switch, branch switch at the same commit, edit and rename. Deleted paths and stale continuations failed. Reproduce with `python3.11 -m unittest discover -s tests -p test_window.py`.

Small-file counterexample on macOS and Python 3.11 using README.md at `f0481c1`. In one process, time 21 calls with perf_counter_ns for each method, first context_batch with the single path and no hashes, then window with consumer lead and the previous key after the first read. The batch took 0.54 ms first, 0.27 ms warm median and 0.39 ms p95. The window took 45.94 ms first, 38.83 ms warm median and 51.21 ms p95. Warm statistics cover 20 calls with nearest-rank p95. Two Git probes per window are expensive. Keep the existing batch default. No model tokens were measured.

## Distribution 1.5.0

At 10:04:52 UTC on 22 December 2026, within 23.13 seconds of the registry timestamp, both public channels matched the [tag build](https://github.com/redcode9/Forkwing/actions/runs/51028623690). A fresh-cache npx install of latest replayed the 21-token synthetic ledger. One offline archive install and comparison per host took 0.817 s for Codex, 0.554 s for Claude Code and 0.519 s for OpenCode. These single observations exclude downloads. The tagged package passed the [recovery example](../journal.md) in all three installation destinations. The selected file contained the reviewed change and the source retained its original content.

- GitHub and npm tarball SHA-256 `45606f451731ca482ed28f9a2536facec29bf586224fad553cceac86d7ee0891`
- GitHub ZIP SHA-256 `691d2a542beb278e843280db5a49fe6eddf94ceb3a9190e8336b7fcf6fc108d8`

## Independent import check and context exchange

On 22 December 2026 a second reader received the pinned date-fns and Zod entry files without the expected targets. The reader independently identified three and six direct paths respectively but could not access the tree listings. The [tree replay](../../bench/js_imports.py) verified every path against both immutable inventories and reproduced 9 hits, 0 missing and 0 extra. The two selected files and the [synthetic controls](context-study.md) are development cases. Repeating the 30 context exchanges yielded 0 failed final checks and one cold dynamic omission. The [blind session handoff](session.md#blind-handoff-control) recovered the chosen compatibility constraint and both checks.

## Distribution 1.12.1

Local builds on 31 December 2026 with `npm pack --ignore-scripts` and `python3.11 bench/package_skill.py`. Only the README and the version differ from 1.12.0.

GitHub published the release on 31 December 2026 with the files of the [tag build](https://github.com/redcode9/Forkwing/actions/runs/52978383199). They have the checksums below. The downloaded tarball installed for Codex, Claude Code, OpenCode and Pi with an empty cache and removed every file again. npm serves the same tarball since 31 December 2026. `npx forkwing@latest` installed it for all four agents with an empty cache and removed it again.

| File | SHA-256 |
|---|---|
| `forkwing-1.12.1.tgz` | `414a3acea7c8c0596b164f117385adc34be55954c37fb49e5f27b3ca5832616a` |
| `forkwing-v1.12.1.zip` | `c03ce73d606dc4f043dc48d2811661e5e33fd1a346d195256f6d2464ef06cf96` |

## Distribution 1.12.0

Local builds on 31 December 2026 with `npm pack --ignore-scripts` under Node 20 and 24 gave the same tarball. `python3.11 bench/package_skill.py` built the zip. All 53 files in the tarball and all 50 files in the zip matched the working tree.

GitHub published the release on 31 December 2026 with the files of the [tag build](https://github.com/redcode9/Forkwing/actions/runs/52968573518). They have the checksums below. All 53 files in the tarball are the same as in the tag. The downloaded tarball installed for Codex, Claude Code, OpenCode and Pi with an empty cache and removed every file again. `npx 'redcode9/Forkwing#v1.12.0'` installed for Claude Code. npm serves the same tarball since 31 December 2026.

| File | SHA-256 |
|---|---|
| `forkwing-1.12.0.tgz` | `b0f7ed55e820df64e7b1aa8538ca82a2f4da193eac6f9201c594d0cc90686b54` |
| `forkwing-v1.12.0.zip` | `c03ce73d606dc4f043dc48d2811661e5e33fd1a346d195256f6d2464ef06cf96` |

## Distribution 1.11.0

GitHub published the release on 29 December 2026 with the files of the [tag build](https://github.com/redcode9/Forkwing/actions/runs/52604333519). All 51 files of the package are the same as in the tagged code. The package installed 17 files each for Codex, Claude Code and OpenCode, and so did `npx 'redcode9/Forkwing#v1.11.0'` for Claude Code with an empty cache. In that installation the choice of the model and the script of the hook ran. npm has not published this version yet.

| File | SHA-256 |
|---|---|
| `forkwing-1.11.0.tgz` | `947e8ebdfcd9fa90d285e3bfd9f5493d7daaa535b7a8b46899e75d693b705f01` |
| `forkwing-v1.11.0.zip` | `af0d1fba74e04373d067aeb69c93b1e60601ecfb67b930b82e2b1f1559b78ba0` |

## Distribution 1.10.1

GitHub published the release on 28 December 2026 with the files of the [tag build](https://github.com/redcode9/Forkwing/actions/runs/52383732556). All 51 files of the package are the same as in the tagged code. The package installed 17 files each for Codex, Claude Code and OpenCode, and so did `npx 'redcode9/Forkwing#v1.10.1'` for Claude Code with an empty cache. The installed `look.py` starts with Python 3.9. The ZIP is the same as in 1.10.0, because it holds the skill only and the skill did not change. npm published the same package later.

- GitHub tarball SHA-256 `14e1952cb55daa7eb85f10140318cd535af58ddc58ab78fc6190bc001c6a6207`
- GitHub ZIP SHA-256 `75d1288f2e2fb3f996f0142238934f8c53507da5eb7728125d2dd10c814168f5`

## Distribution 1.10.0

GitHub published the release on 28 December 2026 with the files of the [tag build](https://github.com/redcode9/Forkwing/actions/runs/52280170927). With an empty cache, `npx 'redcode9/Forkwing#v1.10.0'` installed 17 files each for Codex, Claude Code and OpenCode, and the installed `look.py` opened a small page with Python 3.9. npm published the same file at 18:48 UTC on the same day.

- GitHub tarball SHA-256 `c16ccd17ce5c24c1514f9f05e1c63d99a60530604a9e3558b66fa74ed9d1d341`
- GitHub ZIP SHA-256 `75d1288f2e2fb3f996f0142238934f8c53507da5eb7728125d2dd10c814168f5`

## Distribution 1.9.0

GitHub published the release on 27 December 2026 with the files of the [tag build](https://github.com/redcode9/Forkwing/actions/runs/52183131253). `npx 'redcode9/Forkwing#v1.9.0'` installed 17 files each for Codex, Claude Code and OpenCode, and the installed `look.py` opened a small page with Python 3.9. npm has not published this version yet.

- GitHub tarball SHA-256 `75d7f1b0110ab38627642d2342bdcadb1bf17b24dcd7ee6e9b399af19aae3276`
- GitHub ZIP SHA-256 `1718aebc5c5bd676e36fc491e433be298f7ebee3e30030cd375922c98cf4390c`

## Distribution 1.8.11

GitHub published the release on 27 December 2026 with the files of the [tag build](https://github.com/redcode9/Forkwing/actions/runs/52107360420). With an empty cache, `npx 'redcode9/Forkwing#v1.8.11'` installed 16 files each for Codex, Claude Code and OpenCode. npm has not published this version yet.

- GitHub tarball SHA-256 `9a9c89043460b1dce3aee9827783ea29aef2d4d46a9c386e2c70eb6aa533c82e`
- GitHub ZIP SHA-256 `dca62e7355837399a5f7c59abc3ea9687eb61122d99edaad679e76a6dec07f7e`

## Distribution 1.8.10

GitHub published the release on 26 December 2026 with the files of the [tag build](https://github.com/redcode9/Forkwing/actions/runs/51999045400). With an empty cache, `npx 'redcode9/Forkwing#v1.8.10'` installed 16 files each for Codex, Claude Code and OpenCode. npm published the same file on the same day. With an empty cache, `npx forkwing@1.8.10` installed the same 16 files for all three.

- GitHub tarball SHA-256 `f332056fe1d91e3cd4933f8a5ba54d13fd107a9e91ed1f2e70e2f0ac198debe5`
- GitHub ZIP SHA-256 `dafa8631f7fb8efe0f8f518b601fe1114142ecc6aa1289f42ec350501a778df4`

## Distribution 1.8.9

GitHub published the release on 25 December 2026 with the files of the [tag build](https://github.com/redcode9/Forkwing/actions/runs/51783109063). With an empty cache, `npx 'redcode9/Forkwing#v1.8.9'` installed 16 files each for Codex, Claude Code and OpenCode. The ZIP is the same as in 1.8.8, because the skill itself did not change. This version is not on npm.

- GitHub tarball SHA-256 `9e4f897e105a4d7f89509ba688359cb39f93cdf452d6d4601e95f1537cd6bb8d`
- GitHub ZIP SHA-256 `5a1d2b2874a724e2171c7dd437722e63c8afc18e1777e554e7ce11c2b3df0d2b`

## Distribution 1.8.8

GitHub published the release on 25 December 2026 with the files of the [tag build](https://github.com/redcode9/Forkwing/actions/runs/51776642975). With an empty cache, `npx 'redcode9/Forkwing#v1.8.8'` installed 16 files each for Codex, Claude Code and OpenCode. npm published the same file on the same day. With an empty cache, `npx forkwing@1.8.8` installed the same 16 files for all three.

- GitHub tarball SHA-256 `adcee3d0743c522e992632f03be56c2ae561f5a1deaf301c394bcc0ac229af26`
- GitHub ZIP SHA-256 `5a1d2b2874a724e2171c7dd437722e63c8afc18e1777e554e7ce11c2b3df0d2b`

## Distribution 1.8.7

GitHub published the release on 25 December 2026 with the files of the [tag build](https://github.com/redcode9/Forkwing/actions/runs/51763040329). With an empty cache, `npx 'redcode9/Forkwing#v1.8.7'` installed 16 files for Claude Code. npm has not published this version yet.

- GitHub tarball SHA-256 `ab936e2daece4677a3b7925a10ed309d9db2f4a2b199930d6507838c36d22169`
- GitHub ZIP SHA-256 `269b56664f1afcf2c5ecd96a3f4df50d33b51956d7a5f6c684c87c12ec2ee42b`

## Distribution 1.8.6

GitHub published the release on 25 December 2026 with the files of the [tag build](https://github.com/redcode9/Forkwing/actions/runs/51747036913). With an empty cache, `npx 'redcode9/Forkwing#v1.8.6'` installed 16 files for Claude Code. npm has not published this version yet.

- GitHub tarball SHA-256 `3dcc4f204ee1234a6e8260aed5746e04fc72ffccb9ee1ee0eb3922a99154ae9c`
- GitHub ZIP SHA-256 `1958b4fb846afddb5f884ed3321754558a54861cf94fc340d2e3cb67b5374b32`

## Distribution 1.8.5

GitHub published the release on 25 December 2026 with the files of the [tag build](https://github.com/redcode9/Forkwing/actions/runs/51708766523). With an empty cache, `npx 'redcode9/Forkwing#v1.8.5'` installed 16 files for Claude Code. npm has not published this version yet.

- GitHub tarball SHA-256 `4b88e0fa7dc8e45494af208bd47593368142db9bc42f8bdab73ba1a0882901aa`
- GitHub ZIP SHA-256 `044f7f4803305f795966bb54585e7472d617c94a00a716f6cb05118eb213281a`

## Distribution 1.8.4

GitHub published the release on 24 December 2026 with the files of the [tag build](https://github.com/redcode9/Forkwing/actions/runs/51579930664). With an empty cache, `npx 'redcode9/Forkwing#v1.8.4'` installed 16 files for Claude Code. The skill is the same as in 1.8.3, so the ZIP has the same hash. npm has not published this version yet.

- GitHub tarball SHA-256 `a94a629798f140a332b7584072271de61c965382e8fc142d00bb403e74199fee`
- GitHub ZIP SHA-256 `72fec9992428af50eb361f75e613ac11ff3daa24ad23bb88ef5e7bc634034500`

## Distribution 1.8.3

GitHub published the release on 24 December 2026 with the files of the [tag build](https://github.com/redcode9/Forkwing/actions/runs/51564648119). With an empty cache, `npx 'redcode9/Forkwing#v1.8.3'` installed 16 files for Claude Code. A tarball built from the release branch is identical to the published one and installed 16 files for Codex, Claude Code and OpenCode. npm published the same tarball later that day. With an empty cache, `npx forkwing@latest` installed 16 files for each of the three hosts.

- GitHub and npm tarball SHA-256 `736dac7c9df753be4b6a7b85a55cceb03e5b5b5ee7c472fc84c65764deb54fa9`
- GitHub ZIP SHA-256 `72fec9992428af50eb361f75e613ac11ff3daa24ad23bb88ef5e7bc634034500`

## Distribution 1.8.2

GitHub published the release on 24 December 2026 with the files of the [tag build](https://github.com/redcode9/Forkwing/actions/runs/51505731352). With an empty cache, `npx 'redcode9/Forkwing#v1.8.2'` installed it for Claude Code. A tarball built from the release branch installed for Codex, Claude Code and OpenCode. This version is only on GitHub. npm went from 1.8.0 to 1.8.3.

- GitHub tarball SHA-256 `78621bee9a0f7904ea7f3e5f1c2f6af430219b031a927b8b0c2208912dcd0403`
- GitHub ZIP SHA-256 `609ff3ee3b7de8b6c6a5b8fc2e772105440af651491f99c66b625b81b8cf0032`

## Distribution 1.8.1

GitHub published the release on 24 December 2026 with the files of the [tag build](https://github.com/redcode9/Forkwing/actions/runs/51484274780). With an empty cache, `npx 'redcode9/Forkwing#v1.8.1'` installed 16 files for Claude Code. A tarball built from the release branch installed 16 files for Codex, Claude Code and OpenCode. The scripts and guides are the ones that ran in the [check on new tickets](../tests/shared-check-2.md). This version is only on GitHub. npm went from 1.8.0 to 1.8.3.

- GitHub tarball SHA-256 `c51dcb0862047002c30b8dc7f2ee87279edf13cd24b7a32ea9058b6b4118b7cc`
- GitHub ZIP SHA-256 `ce46c0067e78ffa93882da9e805fb76c194ab583a4ca05ac175416fdc8c6ad5c`

## Distribution 1.8.0

GitHub published the release on 23 December 2026 with the files of the [tag build](https://github.com/redcode9/Forkwing/actions/runs/51267053540). With an empty cache, `npx 'redcode9/Forkwing#v1.8.0'` installed 16 files for Codex, Claude Code and OpenCode. Codex CLI 0.179.0 quoted the headings of the installed skill, and OpenCode 1.19.6 listed it with `debug skill`. In Claude Code with Sonnet 5.6 it loaded by itself for a list of six tasks, started four agents and finished in 52 seconds. For a typo it did not load. These trials used packages built from the candidate just before the last text changes. npm published the same tarball later that day. With an empty cache, `npx forkwing@latest` installed 16 files for each of the three hosts.

- GitHub and npm tarball SHA-256 `b49e7551fcb5681dd2b68dac1c0e98f2e13559bd6e990ba9fefc7611c9fcdb23`
- GitHub ZIP SHA-256 `d25755246260c1c3880d61c32ca456a1bebdd4462f8aaf75e7486394f0fea863`

## Distribution 1.7.0

npm published the package at 23:28:29 UTC on 22 December 2026. The GitHub and npm tarballs matched the [tag build](https://github.com/redcode9/Forkwing/actions/runs/51196830742). The registry still showed 1.6.0 for a short time after npm accepted the upload. With an empty cache, `npx forkwing@latest` installed 14 files for Codex, Claude Code and OpenCode, and `add-helpers` added the Python helpers. Codex CLI 0.179.0 and Claude Code 2.1.356 loaded the installed skill and quoted a heading from it. OpenCode 1.19.6 listed it with `debug skill` in a sandbox, without a model.

- GitHub and npm tarball SHA-256 `c6e8ca23220fd510958778ac8c143447e394315e1602ef3307dae000a156b58c`
- GitHub ZIP SHA-256 `8488a419df4c824f90ff40dac3293ac648cd4f22d6962619bd199ad8167a77ce`

## Distribution 1.6.0

At 10:23:48 UTC on 22 December 2026, within 17.20 seconds of the public registry timestamp, GitHub and npm matched the [tag build](https://github.com/redcode9/Forkwing/actions/runs/51031840205). A fresh-cache npx install of latest replayed the 21-token synthetic ledger. One offline archive install and comparison per host took 0.860 s for Codex, 0.567 s for Claude Code and 0.525 s for OpenCode. These single observations exclude downloads. All three installation destinations passed recovery and model recommendation examples using the tag tarball.

- GitHub and npm tarball SHA-256 `869915149e811f5e8770e4b63165c50da4fb2eb964cda1dd6ed06c684c2775b4`
- GitHub ZIP SHA-256 `5689a8979a7e9d817762cd39b914909e6ac1cac3f849096adb3b1c3192b075d6`
