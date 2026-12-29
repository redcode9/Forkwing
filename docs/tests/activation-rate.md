# Does Forkwing load when you do not name it?

**Result:** yes. In Claude Code it loaded in 48 of 48 sessions with several tickets, split or interrupted work or a migration, and in none of 48 with one clear change or a question. With [293 other skills](#result-only-with-its-description) it still loaded in 47 of 48, but only while Claude Code shows its description. With only its name in the list it loaded in 1 of 48, so type `/forkwing` once if you have dozens of skills.

Forkwing should load by itself for several tickets, split or interrupted work and risky changes. It should stay out of one clear change. So far we had one trial per case.

## Rules, fixed before any run

1. Claude Code runs in a small shop project with the current Forkwing installed. [`bench/activation_rate.py`](../../bench/activation_rate.py) holds 16 requests as a user would type them. None names Forkwing. For eight of them the skill should load, for eight it should not.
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

**What we found without a model.** Claude Code gives the list of all skills [1% of the model's context](https://code.claude.com/docs/en/skills#skill-descriptions-are-cut-short) and drops descriptions beyond that, first those of the skills that you use least. We sent the requests of Claude Code 2.1.358 to a local server and read the list. With 293 other skills, someone who never used Forkwing sends only its name. After one `/forkwing` the description is there again. A review of our first plan found this before any counted run. That plan would have measured only a regular user, because this computer has used Forkwing often.

1. Two cases. **New:** Forkwing is in the list with its name only, set with `skillOverrides` in the project. **Used once:** it has its description, as after one call. In both cases the list has 306 skills, and 236 or 237 of them have no description. We check this with the local server and the usage records of this computer before the first and after the last session, and publish it. Which other skills keep their description can shift a little during the run.
2. The other skills are all 293 in the folder `skills` of [ECC](https://github.com/affaan-m/ECC) at commit `c05b2d6614f62f6db0047669aa4eefb223d478f9`, a large public pack. We leave none out. Of each we install only the name and the description. The text behind it is one sentence that says to go on, so this measures the choice of the skill and not the work after it.
3. The same shop project and requests as in the first test. Sonnet 5.6 and Opus 5.6 at default effort get all 16 requests three times in the case "used once", and the eight requests where Forkwing should load three times in the case "new". That is 144 sessions.
4. A session ends when Forkwing loads, at the first edit or agent, or when the model stops. If another skill loads first, the session goes on, and we list which one it was. If files had already changed when Forkwing loaded, for example through a shell command, it counts as not loaded. The records list these files, without the caches of Python, and we apply this rule when we count.
5. A session that ends with an error of the host is repeated once and listed. A second error counts as not loaded. Claude Code may not update itself during the run, and the records name its version.
6. "Used once" has the goal of the first test for each model: at least 22 of 24 where it should load, and at most two of 24 where it should not. If a model misses it, we change the description, never the requests, and the new text has to pass here, in the first test and with new requests.
7. "New" has no goal, because no text of ours reaches the model there except the name. We publish the rate. If each model loads it in at least 22 of 24, we remove the advice to type `/forkwing` once from the guide and the installer.
8. We expect about $25 and publish the result whatever it is. Two trial sessions with the request "question" showed that the program works. They do not count.

## Result: only with its description

144 sessions on 25 December 2026 with Claude Code 2.1.358. None ended with an error.

| Among 293 other skills | Model | Loaded where it should | Loaded where it should not |
|---|---|---:|---:|
| Used once, with description | Sonnet 5.6 | 23 of 24 | 0 of 24 |
| Used once, with description | Opus 5.6 | 24 of 24 | 0 of 24 |
| New, name only | Sonnet 5.6 | 0 of 24 | not tested |
| New, name only | Opus 5.6 | 1 of 24 | not tested |

**"Used once" meets the goal, so the description stays as it is.** The one miss was the request "parallel": Sonnet started its own agents without loading Forkwing.

**A new user with this many skills gets almost nothing until they call Forkwing by name.** The advice to type `/forkwing` once therefore stays in the guide and the installer. In two more sessions Opus read the file of the skill instead of loading it, and then started agents. By our rules that counts as not loaded.

**Other skills.** In two of the six "migration" sessions of "used once", Sonnet loaded ECC's `database-migrations` first and then Forkwing. With the name only, all six loaded `database-migrations` and none loaded Forkwing. Opus loaded `python-testing` for the request "tests" three times, where Forkwing should stay out.

**The list.** Before and after the run Forkwing had its description in "used once" and only its name in "new", for both models. 236 of the 294 project skills had no description in both cases, and 237 in "new" after the run. Up to five other skills gained or lost theirs in between.

**Cost.** The 36 sessions that ran to their end cost $6.59. For the 108 that we stopped, the recorded tokens come to $14.76 at the same prices, and a little output is missing there. So the total is about $22.

**Limits.** The limits of the first test apply here too. We tested one pack of skills, with short texts in place of the real ones. "Used once" ran on this computer, which has used Forkwing often, and "new" was set with an option and not with a fresh account. With the local server the lists were the same, line by line, as after exactly one call and with an empty account. The [records](activation-crowded.jsonl) hold every session and the lists.
