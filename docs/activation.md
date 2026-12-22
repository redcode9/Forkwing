# Optional offline activation preflight

`bench.activation.preflight(manifest, frozen, observed)` validates declarations for the five-arm comparison. It is an optional Python function. It does not change the default manifest, run a host, activate a skill, fetch tags, authenticate evidence or authorize spending. It calls `bench.compare.preflight` first, requiring its exact skill inventory, immutable observed revision pins, positive budgets and host/model declarations.

`frozen` is an object containing nonempty `host`, `model`, `effort`, a nonempty ordered `tools` list and ordered `review_steps` list, plus `editions` and `tags` maps keyed exactly by A–E. Host, model, edition names and all specified tags must match the manifest. Each observed arm supplies those common fields, its `edition`, `tag`, immutable `revision`, `tag_revision`, exact `skills` list and `evidence`. The observed edition and tag must match the frozen arm values, and the independently observed tag resolution must equal its pinned revision. D and E must share the same revision. Review steps must match the frozen list exactly. Define the actual required steps before collection. Tool and step ordering is significant.

Each arm's `evidence` map must contain exactly `host`, `model`, `tools`, `effort`, `edition`, `tag`, `revision`, `skills`, `review_steps`. Each value is an object with a nonempty `reference` and `independently_verified: true`. Tag evidence must cover both tag identity and its resolution. An independent operator must establish that each reference actually supports the stated field and that an edition name corresponds to the intended upstream product. The function checks declarations only. A fabricated reference, false verification claim, or consistently mislabeled frozen edition can pass. It cannot discover extra plugins omitted from the observed inventory or prove reviews occurred. Inspect evidence and obtain observations independently before use.

Synthetic controls are in [test_activation.py](../tests/unit/test_activation.py). Run `python3 -m unittest tests.unit.test_activation`. Passing them does not establish activation or readiness for a live comparison.

# Which workflows start on the same host?

All five. On 22 December 2026 each one started on OpenCode 1.19.6 without internet access and offered its own skills to the model. Two complete rounds gave the same inventories and no mismatch.

| Workflow | Skills | Plugin commands | Tools | First request |
|---|---:|---:|---:|---:|
| Native | 1 | 0 | 10 | 30,827 B |
| Superpowers 7.1.0 | 16 | 0 | 10 | 40,978 B |
| Oh My OpenAgent 5.1.172 | 1 | 28 | 18 | 83,110 B |
| Forkwing generic | 2 | 0 | 10 | 31,251 B |
| Forkwing adaptive | 2 | 0 | 10 | 31,251 B |

OpenCode adds one built-in skill to the lists it reports. Bytes count compact JSON for a request that says “Reply with OK.” They are not tokens. A larger prompt can carry instructions that pay off later, so size alone says nothing about results.

The [check](../bench/workflows.py) compares tools, skills, commands and the opening instructions with a [frozen inventory](../bench/manifests/workflows.json). It also looks for the review step each workflow documents and hashes the installed source. An extra plugin, an edited source, a missing bootstrap or a missing review step fails. The [release check](../bench/upstreams.py) covers moved tags and look-alike packages. Forkwing generic removes the host guides and model profiles from the same revision.

A match means the workflow was offered. It cannot show that a model used it or performed a review. Oh My OpenAgent normally connects to three remote services. They were unreachable in this test.

To repeat it, install the pinned Superpowers tag, `oh-my-opencode@5.1.172` and `@opencode-ai/plugin@1.19.6` in separate folders with install scripts disabled.

```sh
python3.11 -m bench.common_host --binary opencode --rg rg --superpowers sp --oh-my-opencode omo --host-deps deps
```

The [local pilot settings](../bench/manifests/local-pilot.json) fix the host, model, sampling, limits and versions for every arm.
