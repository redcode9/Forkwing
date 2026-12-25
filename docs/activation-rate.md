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

## Does it still load among 293 other skills? Rules, fixed before the runs

[A study](https://arxiv.org/abs/2610.18522) found that agents load the right skill much less often when a thousand others are installed. Our first test had no other skills of a user.

1. The same 16 requests, the same shop project and the same program, with the current Forkwing. Next to it we install all 293 skills in the folder `skills` of [ECC](https://github.com/affaan-m/ECC) at commit `c05b2d6614f62f6db0047669aa4eefb223d478f9`. We chose the pack because it is large, public and in use, and we leave none of its skills out. About 34 of them are about nearby topics such as parallel agents, orchestration or migrations.
2. Of each other skill we install only the name and the description, which is what a model sees before it loads one. The text behind it is one sentence that says to go on. Real ECC texts could lead a session elsewhere, so this measures the choice of the skill and not the work after it.
3. Sonnet 5.6 and Opus 5.6 at default effort in Claude Code 2.1.358 get every request three times: 96 sessions. A session ends when Forkwing loads, at the first edit or agent, or when the model stops. If another skill loads first, the session goes on, and we list which one it was. If Forkwing does not load before the first edit or agent, it counts as not loaded.
4. A session that ends with an error of the host is repeated once and listed.
5. The goal for each model stays the same: at least 22 of 24 where it should load, and at most two of 24 where it should not. We compare with the first test but claim no cause, because it ran a day earlier with an older version. The description is unchanged since then.
6. If a model misses the goal, we change the description, never the requests. The new text then has to pass here, in the first test and with new requests.
7. We expect about $20 and publish the result whatever it is. Two trial sessions with the request "question" showed that the program works. They do not count.
