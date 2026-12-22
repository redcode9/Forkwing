# Synthetic bounds sensitivity screen

Run `python3 -m bench.power_screen` for an offline simulation of the existing `competitive.bounds` calculation. Use these scenarios to inspect the calculation before a pilot. Sample size and design remain open. It cannot establish real-world coverage when the bounds' independence, weighting or cap assumptions fail.

Each simulated study has 200 equally weighted independent clusters, each contributing one observation per arm. Success is Bernoulli with a common uniform draw shared across arms within a cluster. Conflict draws are independent. In the heterogeneous scenario a shared random ±0.15 success-probability shift induces cluster heterogeneity. Seconds, tokens and cost are fixed within each arm and bounded by 10, 100 and 1. Baseline B and C have success 0.7, seconds 7, tokens 70, cost 0.7 and conflict probability 0.10. The tie uses identical E parameters. Rare conflicts use 0.005 for all arms. The alternative uses E success 0.9, seconds 3, tokens 30, cost 0.3 and conflict probability 0.02. The missing-usage scenario assumes one missing token observation and counts every study as ineligible. It skips the bounds. This branch does not validate the importer.

The table uses seed 1081 and 100 studies per scenario. Coverage means that **all** one-sided bounds for both competitors cover the known generating contrasts and ratios simultaneously. A missing ratio bound is treated as unbounded. Gate passes require every existing quality, latency, conflict, token and cost threshold against both competitors. For nulls this is a false-positive count. For the alternative it is a rejection-power count. The simulated rates have sampling error.

| Scenario | Eligible / generated | Simultaneous coverage / eligible | Gate passes / eligible | Missing usage / generated |
|---|---:|---:|---:|---:|
| Null tie | 100 / 100 | 100 / 100 | 0 / 100 | 0 / 100 |
| Rare conflicts | 100 / 100 | 100 / 100 | 0 / 100 | 0 / 100 |
| Missing usage | 0 / 100 | Not estimable | Not estimable | 100 / 100 |
| Heterogeneous clusters | 100 / 100 | 100 / 100 | 0 / 100 | 0 / 100 |
| Alternative | 100 / 100 | 100 / 100 | 0 / 100 | 0 / 100 |

These finite runs illustrate conservatism under the specified synthetic distributions. Real missingness may depend on outcomes. The generator does not simulate retries, incomplete cluster identification, measurement error, or varying cluster weights. No live data, model usage or spending is involved.

## Sensitivity to the number of independent groups

Repeat the command with `--clusters 40` and `--clusters 3000`, retaining seed 1081 and 100 studies per scenario. The alternative passed 0/100 times at 40 groups and 100/100 at 3,000. Each eligible scenario covered all contrasts in 100/100 at both sizes. All three null scenarios had 0/100 false positives at both sizes. The missing-usage case remained ineligible in every run. With 100 trials, even 0 observed passes permits a true probability up to about 2.95% at one-sided 95% confidence for one specified scenario.

One cluster contributes a single summary for each arm. These controls do not estimate the correlation among repeated tasks inside a real repository. The pilot has no approved spending budget and no complete host meter. No confirmation design can be selected from this screen.
