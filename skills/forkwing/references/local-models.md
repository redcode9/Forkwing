# Local models

Use Python 3.11+ when the project permits reading a local catalog. With an authorized local provider, add `discover_local: true` to the normalized runtime for `resolve`. Use the host's provider namespace and exact observed ID for the current agent and turn. The helper queries only that provider. A configured name or a single installed model cannot establish identity.

To inspect the supported endpoints explicitly, write `{}` for all of them or `{"provider":"ollama"}` for one to `request.json`. Run this from your project. Adjust FW for the installation path.

```sh
FW=.agents/skills/forkwing/scripts/forkwing.py
python3.11 "$FW" local-models < request.json
```

| Provider | Fixed loopback GETs | Match |
|---|---|---|
| `ollama` | 11434 /api/tags and /api/ps | Exact running name and matching digest when present. A missing process list disables adaptation. |
| `lmstudio` | 1234 /api/v1/models | Exact loaded LLM instance ID. Exclude embedding entries. |
| `llamacpp` | 8080 /v1/models | Exact server ID. Explicit router status distinguishes loaded and unloaded models. Otherwise load state stays unknown. Use an alias to hide local paths. |

Read only the fields needed for planning. Keep catalog data local. A model served through a loopback proxy can still depend on a remote provider. Do not infer privacy, authorization, worker capacity, quality or billing from discovery. No proxy settings, redirects, authorization headers, model loads, prompts or downloads are used. A protected or unavailable endpoint can return `unavailable`. There is no background polling.

For a matched model, pass the returned `local_profile` to `repository.context` for the same scope. The helper starts with 20 lines for unknown context or at most 8,192 tokens, 40 through 32,768 and 80 above that. These experimental defaults govern excerpt size only. Lines are not token limits. Keep the existing byte cap and request adjacent lines if a check needs more context. Explicit `lines` takes precedence. Discard old profiles on model or session changes. Never transfer a parent's profile to a worker.

If the host supplies no observation, reports conflicting IDs, or cannot match an active model, keep generic guidance. Model selection and lifecycle stay with the host. A read-only catalog cannot authorize a worker.

## A local-only decision

A host adapter can call `core.eligibility.eligible(policy, observation, now=...)` before recommending a resident model. The adapter must supply a trusted clock, current permission, an independently verified digest, current memory measurements and an enforced network boundary. A catalog, a loopback URL and a worker report cannot supply those guarantees. Keep the same session, provider and model ID in both inputs. A missing value, expired observation, proxy or remote fallback blocks selection. Recheck before dispatch and after any change. Never turn a refusal into permission to use a hosted model.

The check cannot configure the sandbox or verify the sender. Where the host cannot enforce local-only execution, stop. The decision helper never launches a process.

## Request a recommendation

Use `python3.11 "$FW" recommend-local` with one trusted JSON object on standard input. This optional helper never changes a setting or submits a prompt. Ignore its output to keep the current selection. The host must authenticate every input and independently enforce time, spend, identity and privacy limits. Do not pipe model output or a catalog into this command.

Supply a session, provider, task class, default model, required tokens, maximum latency in milliseconds, maximum cost in a single integer unit, quality floor and options. Each option binds a policy and a fresh observation to the same session, provider, model and SHA-256 pin. Use Unix seconds for both timestamps. Enter remaining context after overhead, available memory in bytes and independently measured cost and latency for this task and pin. Unknown capacity rules out a recommendation. Treat a unified memory pool conservatively and never count it twice.

Each row must match the task and fit the limits. For automatic changes, use held-out acceptance counts from comparable independent tasks. The helper chooses the cheapest strictly less expensive candidate whose simultaneous lower quality bound clears the floor. A tie favors lower measured latency. Insufficient evidence keeps an eligible default. An ineligible default produces no recommendation. An explicit `override` selects a fitting model without the quality comparison. Remove it to restore automatic advice. An invalid override blocks selection. Estimates cannot guarantee the cost or time of a future run.

Reproduce a synthetic example from a source checkout. The fixture supplies made-up observations. Never use it to authorize work.

```sh
python3.11 -m bench.local_controls | python3.11 skills/forkwing/scripts/forkwing.py recommend-local
```
