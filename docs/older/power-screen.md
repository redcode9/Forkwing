# How many repositories would a fair comparison need?

At least 300 independent repositories, even when the simulated advantage is large. No confirmation has been run.

```sh
python3.11 -m bench.power_screen --clusters 300 --studies 1000
```

This offline simulation checks two ways to bound the same 15 means. Both keep 95% simultaneous confidence and the same thresholds in the [joint gate](comparison.md#joint-competitive-analysis). The Hoeffding bound uses only the possible range of each value. The [betting bound](../../bench/betting.py) also learns from the observed spread, so it needs fewer repositories. The method follows [Waudby-Smith and Ramdas](https://doi.org/10.1093/jrsssb/qkad009).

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

## Decision for the paid models: the joint gate is not feasible

On 22 December 2026 we compared the simulation with [measured runs](../tests/real-bugs.md#third-set-swe-bench-pro). Claude Code with Sonnet 5.6 solved 20 of 20 tasks alone, with Forkwing installed and with Superpowers. Oh My OpenAgent did not run. This makes a pass on tasks of this kind very unlikely:

- **Success.** The gate needs a lead above five points. A workflow at 100% leaves no room for one. Superpowers would have to fail more than 5% of the tasks.
- **Conflicts.** The gate needs fewer conflicts than each competitor. A single agent edits alone, so all of them have zero.
- **Ties never pass.** The simulation passed 0 of 1,000 studies with equal workflows, as it should.

We looked for tasks with room for a difference in four places: tasks we wrote, ten recent SymPy bugs, 25 bugs from six more projects and SWE-bench Pro. On the tasks we wrote and on SWE-bench Pro the agent alone solved every task. Of the three recent bugs that a reviewer called fair it solved one. That set is too small to say more.

Even with a real lead, 300 repositories with five workflows and five repetitions are 7,500 runs. At the $0.33 per run measured here that is about $2,500, before Oh My OpenAgent, whose price we have not measured.

We therefore do not start the joint confirmation. The thresholds stay as they are and Forkwing makes no claim of superiority. This does not cover weaker models, vague requests or work split between several agents.

The separate [efficiency screen](comparison.md#efficiency-confirmation) may be feasible against Superpowers. The pilot measured a token ratio of 0.80 (0.67 to 0.94), with a limit of 0.85. If 0.80 is the true ratio and the spread stays the same, about 330 tasks with one run each give an 80% chance to pass. That is about $230 for these two workflows. The screen has stricter rules: at least five repetitions, new tasks that no model has seen, and a pass against Oh My OpenAgent too. With five repetitions the same tasks would cost about $1,100 for two workflows. Repetitions may reduce the number of tasks, but we have not measured by how much.

This saving also says little about Forkwing. It never loaded in the pilot, and the agent alone used fewer tokens than both.

## What this means for a confirmation

With five workflows and five repetitions, 300 repositories with one task each take 7,500 agent runs. Use the pilot to estimate the real spread before choosing a size. Freeze the method, the repository order and the sample size before the first confirmation run. Never choose the method after seeing confirmation results.
