# How many repositories would a fair comparison need?

At least 300 independent repositories, even when the simulated advantage is large. No confirmation has been run.

```sh
python3.11 -m bench.power_screen --clusters 300 --studies 1000
```

This offline simulation checks two ways to bound the same 15 means. Both keep 95% simultaneous confidence and the same thresholds in the [joint gate](comparison.md#joint-competitive-analysis). The Hoeffding bound uses only the possible range of each value. The [betting bound](../bench/betting.py) also learns from the observed spread, so it needs fewer repositories. The method follows [Waudby-Smith and Ramdas](https://doi.org/10.1093/jrsssb/qkad009).

## Results

Each cell shows how many of 1,000 simulated studies passed the whole gate with the betting bound. Seed 1081, 22 December 2026.

| Scenario | 200 repositories | 300 | 400 | 1,000 | A pass is |
|---|---:|---:|---:|---:|---|
| Large advantage | 496 | 766 | 932 | 1,000 | Correct |
| Tie | 0 | 0 | 0 | 0 | An error |
| Tie with rare conflicts | 0 | 0 | 0 | 0 | An error |
| Tie with mixed repositories | 0 | 0 | 0 | 0 | An error |
| Success exactly 5 points better | 0 | 1 | 0 | 2 | An error |
| Conflict rate equal | 2 | 0 | 0 | 0 | An error |
| Token ratio exactly 0.85 | 0 | 0 | 0 | 0 | An error |

The Hoeffding bound passed 0 of 1,000 in every cell. In an earlier run of 100 studies it passed the large advantage 100 times at 3,000 repositories.

All bounds held together in at least 993 of 1,000 studies for the betting method in every scenario. The target is 950. In the last three rows the other endpoints strongly favor Forkwing, so only the endpoint on the margin should block the claim.

## What the simulation assumes

- Each repository gives one summary per workflow. Success uses one random draw shared by all workflows. Conflicts are drawn separately.
- Baselines succeed 70% of the time with 7 seconds, 70 tokens, cost 0.7 and 10% conflicts. The large advantage uses 90%, 3 seconds, 30 tokens, cost 0.3 and 2% conflicts. Caps are 10, 100 and 1.
- Time, tokens and cost do not vary within a workflow. Real values will vary and need more repositories.
- A missing token count makes the whole study ineligible.

The large advantage is an example. We have not measured any advantage over a competitor. A smaller one needs more repositories. The simulation also leaves out retries, drift during collection and repositories that share code.

## What this means for a confirmation

With five workflows and five repetitions, 300 repositories with one task each take 7,500 agent runs. Use the pilot to estimate the real spread before choosing a size. Freeze the method, the repository order and the sample size before the first confirmation run. Never choose the method after seeing confirmation results.
