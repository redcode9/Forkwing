# Forkwing roadmap

**GitHub release** [v1.4.0](https://github.com/redcode9/Forkwing/releases/tag/v1.4.0). npm verification pending. **Next release** v1.5.0, recovery under concurrent work. [Open the delivery backlog](backlog.md) for priorities, dependencies, acceptance tests and release gates.

## What works today

| Capability | Demonstrated behavior | Boundary |
|---|---|---|
| Project installation | Codex, Claude Code and OpenCode project directories, upgrade protection and offline tarball | [Host discovery](compatibility.md) does not establish model behavior |
| Planning and review | Dependency ordering, shared resources, optional conflict search, bounded assignments, verification and retry rules | The host supplies permissions, workers and enforcement |
| Recovery | Text patch staging, divergence checks, interruption handling and quarantine in the [simulator](recovery.md) | Concurrent replacement needs exclusive access. Rename and deletion remain unsupported |
| Models | Exact observed IDs including Claude Opus and Sonnet 5.6, optional [local catalog matching](../skills/forkwing/references/local-models.md), [guidance calibration](calibration.md) | Catalog reads tested with fixtures and loopback servers. No independent inference runtime or verified hardware-based selection |
| Context | Python imports, bounded excerpts, incremental reads, test failure summaries | [Public source replays](experiments.md) measured bytes. They do not measure model bills or task success |
| Evaluation | Controlled offline rehearsals, five-workflow schedule, paired estimates and [joint eligibility checks](comparison.md) | No independently metered head-to-head runs. No competitor ranking |

## Release sequence

| Checkpoint | Outcome for users | Backlog |
|---|---|---|
| [1.3.0](backlog.md#v130--accountable-runs) | Inspect a run, verify spend and stop safely | FW-01–05 |
| [1.4.0](backlog.md#v140--from-an-issue-to-a-reviewed-change) | Take an issue through tests, implementation and independent review | FW-06–09 |
| [1.5.0](backlog.md#v150--recovery-under-concurrent-work) | Resume interrupted work without overwriting user edits | FW-10–13 |
| [1.6.0](backlog.md#v160--local-and-hosted-model-selection) | Select eligible models with explicit privacy, hardware and quality constraints | FW-14–17 |
| [1.7.0](backlog.md#v170--context-that-survives-real-projects) | Retrieve relevant multi-language context and transfer a task to a fresh session | FW-18–21 |
| [1.8.0](backlog.md#v180--matched-pilot-and-host-coverage) | Inspect a matched pilot, cost reconciliation and feasible study design | FW-22–25 |
| [1.9.0](backlog.md#v190--migration-and-independent-confirmation) | Try a reversible migration and inspect independently reproduced results | FW-26–29 |
| [2.0.0](backlog.md#v200--stable-orchestration-contract) | Adopt a stable, documented orchestration contract with a rollback path | FW-30–32 |

## Verification scope

FW-01–05 passed within the controlled local scope. [Ledger v1](ledger.md) defines the replay format. The [native probe](experiments.md#native-child-follow-up) verifies thread identity and cancellation with scripted responses. A release must have a working demonstration and a reproducible failure test. See the [common gate](backlog.md#common-release-gate).

## Release log

| Release | Commit | Checks | Distribution and limitations |
|---|---|---|---|
| [1.4.0](https://github.com/redcode9/Forkwing/releases/tag/v1.4.0) | [aaf7f0c](https://github.com/redcode9/Forkwing/commit/aaf7f0cfea334b02101a0fb2f1ad421eaa8ef75c3b164182e1333409e17ae6c5) | [Main](https://github.com/redcode9/Forkwing/actions/runs/51026137095) and [tag](https://github.com/redcode9/Forkwing/actions/runs/51026264425) passed. 142 Python, 4 npm and 7 native checks. | [GitHub assets](experiments.md#distribution-140) published. npm pending. Five seeded review cases, no live comparison. |
| [1.3.0](https://github.com/redcode9/Forkwing/releases/tag/v1.3.0) | [01f2962](https://github.com/redcode9/Forkwing/commit/01f296252f51a44e4c3211ecbbd94d18bf2f3975901836c577949a982e086a23) | [Main](https://github.com/redcode9/Forkwing/actions/runs/51023345830) and [tag](https://github.com/redcode9/Forkwing/actions/runs/51023473773) passed. 126 Python, 4 npm and 7 native checks. | [npm](https://www.npmjs.com/package/forkwing/v/1.3.0) and GitHub verified. [Hashes and propagation delay](experiments.md#distribution-130). Synthetic provider only. |
| 1.3.0 scope FW-01 | [ce24029](https://github.com/redcode9/Forkwing/commit/ce2402926f92265fc81886d93a97e79999e80910124803581e0ab4a2f2eb6032) | [CI](https://github.com/redcode9/Forkwing/actions/runs/51011181860) and [negative tests](../tests/unit/test_distribution.py) passed | [Three clean installs and archive parity](experiments.md#fw-01--public-release-check) on 1.2.0 |
| 1.3.0 scope FW-02, FW-05 | [141a87b](https://github.com/redcode9/Forkwing/commit/141a87bd663f83472fa10ec0f2fc21c5a6028d13ee17d788580f632afe58f240) | [CI after import correction](https://github.com/redcode9/Forkwing/actions/runs/51011881612) and [replay tests](../tests/unit/test_ledger.py) passed | [Synthetic retry](ledger.md) counted 21 tokens. All seven event deletions returned unknown usage. No live billing evidence. |
| 1.3.0 scope FW-03 | [4075be9](https://github.com/redcode9/Forkwing/commit/4075be9bdae0cc1322cb0708732a3e9709e57fef14a2b486301aa5d6e99af5de) | [CI](https://github.com/redcode9/Forkwing/actions/runs/51012489177) and [fault tests](../tests/unit/test_broker.py) passed | [Local response bytes only](experiments.md#fw-03--local-response-ceilings). No live provider enabled. |
| 1.3.0 scope FW-04 | [251ba60](https://github.com/redcode9/Forkwing/commit/251ba60aab5585792953b312f11f3957db9c4fbb1b31adb1c1e902720e64c0e1) | [CI](https://github.com/redcode9/Forkwing/actions/runs/51022918111), [native tests](../bench/probe_codex.py) and [six cases](experiments.md#native-child-follow-up) | Both child trees stopped. Synthetic provider only. [Demo controls](../bench/demo/README.md) are ready for a matched provider. |
| 1.4.0 scope FW-06, FW-07 | [8606570](https://github.com/redcode9/Forkwing/commit/8606570dd54c6f01e03a3767ad783ed82e7da30409a5ff94ef4144fea0220104), [35e2017](https://github.com/redcode9/Forkwing/commit/35e20177610520f7b29ce5134994210b93f37be437d8b4ffbc7e768634842b21) | [CI](https://github.com/redcode9/Forkwing/actions/runs/51013922348), [intake](https://github.com/redcode9/Forkwing/blob/35e20177610520f7b29ce5134994210b93f37be437d8b4ffbc7e768634842b21/tests/unit/test_issue.py), [regression](https://github.com/redcode9/Forkwing/blob/35e20177610520f7b29ce5134994210b93f37be437d8b4ffbc7e768634842b21/tests/unit/test_regression.py) | Missing grant blocked, typo stayed local, tenant assertion failed then passed. Requires trusted external evidence. [Protected directory regression](https://github.com/redcode9/Forkwing/commit/25ab785351d3fdc3bc3e5693110de748be92b0967d7e843b62c32827db43d5d7) passed. |
| 1.4.0 scope FW-08, FW-09 | [5e37a12](https://github.com/redcode9/Forkwing/commit/5e37a1201b86771044a96e85e01be0796c4dc1f72abcdca8832dc82385936705) | [CI](https://github.com/redcode9/Forkwing/actions/runs/51024577065) and [packet tests](../tests/unit/test_review.py) | [Three seeded failures blocked](experiments.md#fw-0609--review-a-change-from-the-issue-to-the-diff). Both reviews agreed. |
| Separate branch FW-18, FW-19 | [f0481c1](https://github.com/redcode9/Forkwing/commit/f0481c17adffb75497014ca9089bc4b3d459be612327625c886b63f37818ab6d), [ebc4c98](https://github.com/redcode9/Forkwing/commit/ebc4c983f2c0a1f346b416d74287e6fca4f52eaa24d5926d4221c26c1ed38782) | [CI](https://github.com/redcode9/Forkwing/actions/runs/51014608616) and [replays and tests](https://github.com/redcode9/Forkwing/blob/ebc4c983f2c0a1f346b416d74287e6fca4f52eaa24d5926d4221c26c1ed38782/docs/experiments.md#fw-18--direct-source-suggestions) | Nine of nine direct edges on two files. Exact 140,541-byte reconstruction. Window reads were slower on small files. Held for 1.7. |
| [1.2.0](https://github.com/redcode9/Forkwing/releases/tag/v1.2.0) | [e018591](https://github.com/redcode9/Forkwing/commit/e018591e170629283bc05634c024926ddeaea1632fcf623c18130fd268669359) | [Main](https://github.com/redcode9/Forkwing/actions/runs/51000927460) and [tag](https://github.com/redcode9/Forkwing/actions/runs/51001063387) passed. 111 Python, 3 npm and 3 native checks passed locally. | [npm](https://www.npmjs.com/package/forkwing/v/1.2.0) and GitHub archives matched. Fresh npx install verified. Local models tested with stubs. |

## Comparing workflows

[Superpowers](https://github.com/obra/superpowers/tree/522986dabe61efd8bee711a6ffe30df679cf6195) offers plan-driven execution and review. [Oh My OpenAgent](https://github.com/code-yeongyu/oh-my-openagent/tree/3b7f0196ad29d69bebef773d7a0b7a401be8ba4e) offers agent graph orchestration. The migration test covers onboarding, delivery, interruption and switching back. Match editions and verify the actual loaded versions. On 22 December 2026 both the npm latest tag and the GitHub latest release for Oh My OpenAgent pointed at 5.1.164 while the candidate manifest specifies 5.1.172. Resolve the discrepancy before collecting results. Never silently substitute versions.

Read the [development goal](goal.md), [research decisions](research.md) and [competitive claim gate](backlog.md#competitive-claim-gate). A stable software release and a measured competitive advantage are separate outcomes.
