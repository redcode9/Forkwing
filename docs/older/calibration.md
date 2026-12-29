# Choosing instruction detail

Use `python3.11 bench/calibrate.py < tests/fixtures/calibration.json` to check the file format. This synthetic example must produce a null recommendation.

Compare minimal, concise, guided and structured on the same host, observed worker model, provider, role and task class. Hold the base, tools, budget, permissions and evaluator fixed across styles. Randomize order. Each task provides the same number of boolean acceptance outcomes per style. Count crashes, timeouts and regressions as false. Use distinct tasks for training and held-out verification. Freeze the split, repeat count and minimum absolute gain before collecting results.

The tool weights tasks equally and selects the highest training success rate, preferring concise on ties. It checks that single candidate against concise on both splits. Overlapping task IDs or incomplete pairs are rejected. Only explicitly matched, observed, non-synthetic inputs can yield a recommendation.

This is a screening rule. It cannot verify declarations, detect near-duplicate tasks or establish statistical significance. Inspect sample size, uncertainty, costs and independent evidence before copying a reviewed recommendation into assignment.calibration. Nothing is installed automatically. A change to host, provider, worker, role or task class invalidates the recommendation. High risk, retries and tool failure keep their existing safeguards.

With two or more holdout tasks, `holdout_leave_one_out` reports the minimum and maximum gain after dropping each task in turn. The training winner stays fixed. If removing any one task brings the gain below the declared margin, the tool withholds the recommendation. This range measures sensitivity to individual tasks. It has no confidence level. With one holdout task the range is null and the original screening rule applies. Treat such a result as exploratory.
