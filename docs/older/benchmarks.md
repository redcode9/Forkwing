# Benchmark protocol

For the three-arm smoke replay, run `python3.11 bench/runner.py --manifest bench/manifests/smoke.json --offline` followed by `python3.11 bench/report.py --input out/smoke --output out/report`. Smoke verifies the harness. Each of eight trusted Python fixtures must fail an assertion on the base and pass its reference. The client and service use separate pinned Git histories. The dashboard fixture models its interface in Python. Every randomized arm replays the same scripted solution in a fresh checkout with simulated skill inventory. Clean evaluation runs separately. Only the replay is timed as candidate work. This cannot measure model performance.

Python audit hooks reject socket operations in the runner and evaluator. This guard assumes trusted fixtures and Git. It is not a security sandbox. Never use these scripts to evaluate untrusted submissions. Infrastructure errors abort the run. A failed assertion counts as a candidate failure. Review the process exit code before using existing output.

- out/smoke contains the frozen manifest, fixture pins and raw JSONL with a manifest digest.
- out/report contains report.md, runs.csv and aggregate.json. Recompute from the same raw files and seed. Timings change on a new run.
- out/latency.json records warm function and new-process measurements in milliseconds. One warmup precedes 200 function calls or 20 CLI calls. Reported p95 uses nearest rank. No model is involved.

## Legacy three-arm pilot

The three-arm report is descriptive only. Use the [five-arm protocol](comparison.md#efficiency-confirmation) for new comparisons. Arm letters differ between the two plans.

The pilot dry-run prints 72 planned runs. Live execution is disabled. A budget and a verified isolated driver are missing. Before any campaign freeze fresh tasks, functional prompts, answers, limits, model, effort, versions, evaluator, prices, commits, random seed and thresholds. Pin [Superpowers upstream](https://github.com/obra/superpowers) and both workflow documents to a reviewed commit. Preserve its recommended reviews. Never grant contestants access to hidden tests or reference fixes. Use external isolation, clean sessions, matching tools, network and sandbox policies. Confirm actual loaded skills and role overrides. Use deterministic fixture-only approvals and count unresolved questions as blocked.

Compare native A, Superpowers B and Forkwing C. Keep end-to-end and approved-plan runs separate, each with fixed or free routing. Separate configured and observed identities. Charge all attempts from request through final answer including waiting, timeouts and retries. Keep external evaluation separate. Count input and output once including cached and reasoning subsets. Report measured and estimated costs separately. Missing child usage precludes savings claims.

The report pairs B and C by task and repetition. It averages repetitions within tasks and weights classes equally for the contrast. It uses 10,000 seeded stratified task resamples. A missing denominator leaves the ratio undefined. External failures invalidate matched blocks and require fresh full-block reruns by the operator. Keep originals. Only consider an efficiency claim for a preregistered fixed end-to-end confirmation with complete token coverage, no critical violations, success difference lower bound above −0.02 and token-per-success ratio upper bound below 0.85. Otherwise report inconclusive. Use at least 40 new tasks and five repeats for confirmation, increasing independent tasks after pilot power analysis. Keep generic, local-only and serial-writer ablations separate.

## Compact communication

Run `python3.11 bench/compact.py` for out/compact.json. The two synthetic comparisons
use a minified full scheduling request versus one guided API assignment, and 1,000
successful test lines followed by one failure versus its bounded JSON preview.
Both include the terminating newline. CI checks selected evidence survives and
the examples shrink. Full state is a deliberately verbose baseline, not an observed
competitor workflow. Small inputs can grow. Byte reductions cannot establish token
savings, solve rates or billing changes.
