# Local catalog observations

On 22 December 2026 on macOS arm64, all three endpoints initially returned unavailable. Each runtime then ran separately with a disposable home and empty model directory, its listener on loopback and outbound IP connections restricted to loopback. Two consecutive calls to the [catalog command](../../skills/forkwing/references/local-models.md) on each ready server reported an empty catalog. The first Ollama probes during device discovery returned unavailable. The same command succeeded after startup. Server readiness matters.

| Binary | Start in the isolated environment | Observation |
|---|---|---|
| [Ollama 0.40.25](https://github.com/ollama/ollama/releases/tag/v0.40.25) | Set OLLAMA_NO_CLOUD=1, OLLAMA_HOST=127.0.0.1:11434 and OLLAMA_MODELS to an empty directory. Run ollama serve. | GET /api/tags and /api/ps returned HTTP 200 after startup. The GPU watchdog timed out and the server selected CPU. |
| [LM Studio llmster](https://lmstudio.ai/download?os=mac) 0.1.6-1 | Start llmster and use lms server start --bind 127.0.0.1 --port 1234 | GET /api/v1/models returned an empty list. Background extension lookups failed under the network restriction. Shutdown exceeded 15 seconds. The listener and process were gone on follow-up. |
| [llama.cpp b13599](https://github.com/ggml-org/llama.cpp/releases/tag/b13599) | Run llama-server --host 127.0.0.1 --port 8080 --models-dir DIR --no-models-autoload --no-webui | GET /v1/models returned an empty list. A separate server with --api-key-file required a credential. The unauthenticated GET returned HTTP 401 and the helper reported unavailable. |

## Did discovery load a model?

Use [two quantizations of stories15M](https://huggingface.co/ggml-org-dev/stories15M/tree/7ab42450e893fb3e3e2831676418ebf062aa5be6) for the next control. Check the SHA-256 digests before setup.

- stories15M-q4_0.gguf — `66967fbece6dbe97886593fdbb73589584927e29119ec31f08090732d1861739`
- stories15M-q8_0.gguf — `2eda49203f2f044f3dddf29a7dd7cc861ef5a0340f518a19613d73ba6d9c06b6`

Point DIR at the two files. Append `--models-max 2 --no-warmup -ngl 0 -c 512`. During setup only, use the [router control API](https://github.com/ggml-org/llama.cpp/blob/b13599/tools/server/README.md#post-modelsload-load-a-model) to load both IDs, then unload the second for the final condition. Wait for the requested state. At each step read /models before and after the Forkwing call. Send no prompts. The helper uses only GET /v1/models.

| Q4 / Q8 before | Forkwing 1.5.0 | Revised parser | Q4 / Q8 after |
|---|---|---|---|
| Unloaded / unloaded | Unknown / unknown | Unloaded / unloaded | Unloaded / unloaded |
| Loaded / loaded | Unknown / unknown | Loaded / loaded | Loaded / loaded |
| Loaded / unloaded | Unknown / unknown | Loaded / unloaded | Loaded / unloaded |

The six state readings matched the independent endpoint after the fix. These are two model files for one architecture. Neither observed capacity nor the model serving a later request follows from a catalog. There were no inference requests or quality measurements. Keep the fixture files out of the release.

## Alias and digest drift

In the disposable Ollama environment, create tiny-control from the Q4 file using a Modelfile with one FROM line. Run `ollama cp tiny-control tiny-alias`. Both names shared one digest. The catalog call reported both unloaded. Reading /api/tags on either side returned the same mapping. Recreate only tiny-control from Q8. Exactly one of the two digests changed. The [fixture](../../tests/unit/test_catalog_controls.py) separately injects a mismatch between the inventory and the running list. That disagreement must reject the entire snapshot. Names alone cannot pin model contents.

For a separate setup check, start Ollama with two permitted loaded models and one parallel request per model. Use the Ollama preload operation with no prompt for each distinct digest, a 512-token window and CPU execution. Both appeared in /api/ps and the helper reported both loaded. Unload tiny-control using a zero keep-alive. The process list then contained one entry and the helper marked only tiny-alias loaded. The name to digest mapping of running models matched before and after each catalog read. Preloading belongs to test setup and is never performed by Forkwing discovery.

## Separate network denial control

Run `python3.11 -m bench.probe_local` on macOS. Inside the project's deny-by-default sandbox a socket connection to a listening local sentinel raised PermissionError. The sentinel observed no connection. The eligibility check accepted a synthetic local observation, rejected a proxy and rejected cloud fallback. See [field-by-field refusal cases](../../tests/unit/test_eligibility.py).

In a separate process test, verify the pinned Q4 digest above, then use an empty disposable home and the macOS sandbox-exec profile `(version 1)(allow default)(deny network*)`. Restrict writes to the disposable directory and /dev/null. With PATH limited to system tools and HF_HUB_OFFLINE=1, launch both a Python socket control and the official arm64 b13599 llama-completion binary under that profile. A connection to 127.0.0.1:8080 raised PermissionError. The following local CPU command exited successfully and produced 32 bytes of standard output.

```sh
llama-completion -m "$Q4" --no-warmup -ngl 0 -c 512 -n 4 -p 'Once upon a time' --seed 42 --temp 0
```

This one inference run used an explicit local file outside catalog inspection. The host enforced network denial. The command did not exercise a coding agent, a cloud service or automatic model selection. No quality, general containment or billing claim follows.

## Two LM Studio instances

In the isolated home, place the two files in separate model subdirectories. Use `lms load KEY --identifier ID --gpu off -c 512 --parallel 1` for each, assigning local-0 to Q8 and local-1 to Q4. Model setup timed out after 60 seconds during initial runtime extraction. After extraction, a repeat with a 180-second ceiling succeeded. Use `lms unload local-1` for the final condition.

The first read returned two unloaded keys. The second returned both loaded aliases. The third returned local-0 loaded and the Q4 key unloaded. The loaded_instances lists matched across each catalog read. The endpoint returned unavailable after shutdown. The three runtimes have now been exercised with two local files each. These checks cover state reporting, without comparing model quality.

## Pinned local session

A second control combined the actual server with the eligibility gate. Start a fresh llama.cpp b13599 server using the verified Q4 file and the arguments below. Give the process a disposable home, no credentials and a sandbox profile denying network-outbound. Permit writes only to the disposable directory and /dev/null. Use a vacant loopback port and verify server ownership independently.

```sh
llama-server --host 127.0.0.1 --port 8080 -m "$Q4" --alias tiny --no-webui --no-warmup -ngl 0 -c 512 --offline
```

Wait for /health to report ok. A process using the same profile received PermissionError when connecting to this listening port. The trusted local test driver outside the server sandbox verified the running process, the alias in /v1/models and the file digest again. It used the current session ID, a 30-second validity window, a 32 MiB minimum free RAM check against vm_stat and a zero VRAM requirement for CPU only. These thresholds apply to this small control only.

The [gate](../../skills/forkwing/scripts/core/eligibility.py) refused three changes to the verified configuration before dispatch. They were a proxy flag, permission to fall back remotely and a different digest. The unchanged local observation passed. Only then did the driver send one /completion request for four tokens with seed 42, temperature zero and the same public prompt as above. The server returned four predicted tokens and exited after the test. The negative cases test the decision boundary. They do not prove that an arbitrary host reports a hidden proxy honestly.
