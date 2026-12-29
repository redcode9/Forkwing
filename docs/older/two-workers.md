# Two-worker loopback experiment

Run `python3 -m bench.two_workers` to inspect real planner decisions for the existing API/UI fixture and a variant where both tasks write `shared/export.py`. The first decision requests two spawns; the shared-file decision selects one local task. Run `python3 -m unittest tests.unit.test_two_workers -v` to test those decisions and the event-correlation checks.

To run the optional native experiment, supply the path to a standalone macOS Codex binary.

```sh
python3 -m bench.two_workers --native /path/to/codex
```

Each condition copies the binary to a new disposable home and starts a bounded synthetic Responses API on loopback. A disposable key authenticates requests. The existing macOS sandbox denies network access other than that endpoint, denies reads under `/Users`, and is verified before Codex starts. A failed verification aborts the run. The scripted provider translates the planner's spawn actions into native tool calls, then correlates completed spawn events and distinct thread IDs with provider requests containing each child task. The shared condition scripts no spawn. There is no external inference or paid call.

On Codex CLI 0.179.0, the separate plan produced two distinct native child threads and observed API and UI task markers in child requests. The shared plan produced zero child threads. This verifies thread creation and task delivery in this controlled script. It does not show real model planning, simultaneous execution, completion of software changes, isolation of child writes, or performance. The shared condition tests the absence of spawns; it does not execute the planned local task.

Two repeat runs observed six and seven provider requests for the separate plan and one each for the shared plan. Request count is not worker count. The probe checks the exact set of native and provider thread IDs, then discards IDs. It signals the process group on exit. Detached descendants remain unverified.
