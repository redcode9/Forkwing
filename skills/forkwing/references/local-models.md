# Local models

Use Python 3.11+ when the project permits reading a local catalog. With an authorized local provider, add `discover_local: true` to the normalized runtime for `resolve`. Use the host's provider namespace and exact observed ID for the current agent and turn. The helper queries only that provider. A configured name or a single installed model cannot establish identity.

To inspect all supported endpoints explicitly, run this from your project. Adjust FW for the installation path.

```sh
FW=.agents/skills/forkwing/scripts/forkwing.py
echo '{}' | python3.11 "$FW" local-models
echo '{"provider":"ollama"}' | python3.11 "$FW" local-models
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
