# Architecture and trust boundaries

The lead owns authorization, tools, integration and the final verdict. The portable instructions are the default. The Python helper reads JSON from stdin and emits one JSON value on stdout. Errors return nonzero. Run it at the workspace root so link checks use the correct filesystem. It never starts models. Only the simulator writes artifacts and accepted text patches.

## Local catalog discovery

The [toolkit](../skills/forkwing/references/toolkit.md#local-catalogs) lists the allowed loopback endpoints. Only `local-models` and an explicitly opted-in `resolve` read them. Discovery never changes permissions, loads weights or requests inference. Catalog metadata can contain private paths. Keep it on the machine.

## Identity and policy

Use the version 1 [runtime fixture](../tests/fixtures/runtime.json). The caller must authenticate host facts. Each observation belongs to exactly one scope. Supply observed only for a host-reported identity. Evidence entries contain source, id and optionally scope. Only host.turn and host.agent contribute observations. Reset observed and evidence when crossing scopes. Conflicts preserve both signals and use generic. Requested and configured values remain separate.

The provider key selects a namespace. Exact entries precede explicit aliases, then full-string patterns. The date pattern recognizes the GPT-4.1 spelling without asserting that every matching snapshot exists. Profiles record source links for name recognition only. Set generic to true to disable recognition. No family has a performance advantage encoded.

For delegation set capabilities.spawn, permission and instructions_allow to true only after checking tools, policy and the user request. Set depth for children and local_only to suppress delegation. For parallel writes also confirm capabilities.isolated_writes, copies_verified and boundaries_enforced. Check copies contain required local edits. These flags attest to host controls. The helper cannot enforce isolation.

For child selection use required_child or provide a quality_floor and comparable catalog entries with id, provider, role, tools, available, authorized, data_allowed, comparable, quality and cost. The policy filters against required_tools and stays within the provider. Missing measurements default to inheritance. An unavailable mandatory selection raises an error. Recheck role overrides, identity and effort in the host.

## Scheduling

The [state example](../tests/fixtures/state.json) combines runtime, plan, states, starts, resources, budget and optional history. Use the same units for serial, parallel, startup, exchange and integration. Supply comparable history only. Set substantial false on trivial nodes. Encode symbols, ports, generators and database names in resources. Paths are normalized repository-relative names. The simulator accepts exact write files. Use an explicit high-risk reviewer node after integrated changes.

A stable longest-path order breaks ties by ID. Recompute after each result. The smallest limits across policy, host_limits, user_limits, resources and limits apply. Budgets use seconds, tokens or cost with total, remaining and optional next per assignment. Set hard and enforced only when independently guaranteed. The 15% reserve is an advisory scheduling rule. Supply up-to-date remaining quantities net of commitments. The host must enforce timeouts and billing.

## Simulator

See [the end-to-end test](../tests/conformance/test_run.py). Run.start binds a worker and revision. Run.submit validates results against that assignment and an exact text replacement map. Treat all child evidence as claims. Supply independently collected checks to verify and finish. A deterministic failure needs a new plan. Interrupt handles one transient retry. Quarantine holds resources until the lead confirms exit and updates state.

Run.log is a private temporary JSONL file. Identifiers are hashed and summaries are omitted. No remote telemetry. Keep checkpoint data private and separate from logs. Restore with trusted state, worker identities and actual patches. A stale branch is blocked for replanning by the lead. Use exclusive workspace access during integration. The simulator checks file content before writing but has no OS lock or transactional multi-file rollback. It supports text creation and replacement only. Review renames, deletions, binary patches and generated changes manually. Never run untrusted code through the simulator.

The schema interpreter implements only the keywords in the bundled version 1 contracts. Host extensions and scheduling heuristics require trusted normalized input. Tests compare a hand-authored portable decision table against helper actions. They cannot establish that a model follows every instruction.

## Runtime controls

A delegating caller must explicitly use the normalized root agent ID `root`.
Child scopes always stay local. Unknown active owners count against available starts.
A timeout with an active writer holds its scope until the lead confirms exit with
Run.release using the same worker identity. Denied actions cannot use this retry path.
Before finish, the coordinator compares the workspace against its last accepted snapshot.

Use `adapt` with a runtime and host-specific normalized fields described in the
[host notes](../skills/forkwing/references/hosts/). The caller supplies authoritative
scope and effective configuration on every turn. CLI `check-result` checks shape only.
The coordinator binds identity, revision and attempt before integration.

### Optional duration estimates

Set `estimated_ms` to a positive integer on every plan node to prioritize the longest estimated remaining dependency path. Use estimates from comparable past work. Omit them when unavailable. A partial set keeps the existing depth order. Ties use task IDs. Resource conflicts, isolation and budget checks still apply. See the [synthetic experiment](older/research.md#duration-weighted-task-priority).

### Conflict search and routing

Set `plan.batch_search` to true to search compatible sets when 2–32 substantial builders are ready, at least two slots are available, delegation is permitted and the overhead rule permits parallel work. The search checks active claims and existing resource, path and isolation rules. It maximizes the sum of remaining-path ranks, then batch size, then plan priority. Three slots and 32 candidates permit at most 5,488 nonempty subsets. Other cases retain greedy ordering. This is a scheduling suggestion. The host must serialize reservations and recheck state before starting work.

Set `runtime.conservative_routing` to true for a fixed, comparable candidate catalog. Supply `held_out: true`, `independent_tasks` and `accepted` per candidate from independently verified matched evaluations. The helper replaces the point quality estimate with wins/n minus sqrt(log(K/0.05)/(2n)) for K comparable candidates in the role. Select the least expensive eligible candidate clearing the quality floor. Missing evidence leaves no automatic choice for that entry. Explicit mandatory models retain precedence. Never count retries as independent tasks.

Usage aggregation accepts exact replay of an agent and sequence pair. It rejects conflicting replays, out-of-order new events, decreasing cumulative counts and cache counts exceeding input. A failed Codex attempt makes the session partial even after a later successful turn. The host must still authenticate the event stream and account for omitted workers.

Why the helpers are written in Python is explained in [language.md](language.md).
