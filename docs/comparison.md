# Five-arm comparison plan

Run `python3.11 bench/compare.py --dry-run` to print the seeded schedule. A is native, B Superpowers, C Oh My OpenAgent, D Forkwing generic, and E Forkwing adaptive. The schedule is a plan, not measured performance. The existing smoke and pilot remain separate.

The manifest deliberately leaves revisions, model, host, token limit and cost limit unset. Review and pin each actual upstream and configuration before a campaign. Preflight requires exact observed skill inventories and finite positive budgets; a driver must independently verify revisions, isolation and enforcement. No live driver or spending estimate, or usage coverage measurement is provided. Live execution is disabled.

Compare matched tasks and repetitions only after validating their provenance and complete observations. Report same-host comparisons separately from cross-host comparisons: host, model, tooling and configuration differences confound the latter. Missing usage or prices means cost and coverage are unknown, not zero. Do not infer savings from incomplete records.


Use `python3.11 bench/compare.py --results records.jsonl` for offline external records. Each JSON line must contain `task`, integer `rep`, `arm`, nonempty `host`, boolean `success`, and optionally nonnegative numeric `tokens` and `cost` (or null for unknown). Exactly one record for each planned task, repetition and arm is required. Invalid, duplicate, extra or missing records abort. Output separates complete blocks with one shared host from blocks spanning hosts, and includes counts of records with token and cost values; unknown values remain null. The importer validates structure and completeness, not provenance, isolation or measurement accuracy. Review those independently before interpreting any comparison.

Preflight requires a full lowercase 40-character commit pin for every arm and an exact match to independently observed revisions, as well as exact observed skills. These checks do not establish that a commit or host is trustworthy.
