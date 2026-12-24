# Does Forkwing load when you do not name it?

**Result:** yes. In Claude Code it loaded in 48 of 48 sessions with several tickets, split or interrupted work or a migration, and in none of 48 with one clear change or a question.

Forkwing should load by itself for several tickets, split or interrupted work and risky changes. It should stay out of one clear change. So far we had one trial per case.

## Rules, fixed before any run

1. Claude Code runs in a small shop project with the current Forkwing installed. [`bench/activation_rate.py`](../bench/activation_rate.py) holds 16 requests as a user would type them. None names Forkwing. For eight of them the skill should load, for eight it should not.
2. Sonnet 5.6 and Opus 5.6 get every request three times: 96 sessions. A session ends when the skill loads, at the first edit or agent, or when the model stops. A skill that loads only after the first edit counts as not loaded.
3. A session that ends with an error of the host is repeated once and listed.
4. The goal for each model is at least 22 of 24 where it should load, and at most two of 24 where it should not.
5. If a model misses the goal, we change the description, never the requests. The new text then has to pass with new requests too.
6. We expect less than $10. The project is tiny and no other skills of a user are installed, so rates in real setups can be lower.

## Result: the goal is met

96 sessions on 24 December 2026 with Claude Code 2.1.358. None ended with an error.

| Model | Loaded where it should | Loaded where it should not |
|---|---:|---:|
| Sonnet 5.6 | 24 of 24 | 0 of 24 |
| Opus 5.6 | 24 of 24 | 0 of 24 |

Before loading the skill, the models at most listed or read files. Because the result is so clear we also read the sessions marked "no work". Many of them did make the change, with a shell command such as `sed`, which our program does not count as an edit. None of them had loaded the skill, so the counts stay the same.

The 32 sessions that ran to their end cost $2.82. The 64 that we stopped report no price. We estimate less than $6 for everything.

**Limits.** 16 requests in one tiny project, three times each, are not 96 different situations. We wrote the requests ourselves and knew the description of the skill. Other installed skills or plugins can compete for the same request. Codex and other hosts were not measured. The [records](activation-rate.jsonl) list every session.
