# What the next version must show

Written on 1 January 2027, before these results exist. The next version waits until every line is met. A failed line leads to a better Forkwing and a new test, never to an easier rule. We publish failures too.

**1.13.0 came out on 1 January 2027 before all lines were true.** The maintainer decided this that evening. The open lines are named in the changelog and on the results page. They stay as they are, for the version after it.

No test can promise the best result for every project. "Better" here means better in the tests below, and we name what we did not test.

| | Must be true | Today |
|---|---|---|
| 1. Large lists, strong model | One session gets twenty large tickets. Forkwing solves at least as many as the same agent without it, in each of three rounds, and more in total or for at most 0.6 times the price | [First of three rounds passed](tests/twenty-at-once.md): 20 against 19 solved, for 0.42 times the price. With ten at once: 19.0 against 19.7 solved of 20, for 0.44 times the price |
| 2. Nobody asks for low cost | The same words as without Forkwing. Long tasks go to agents with the small model by themselves | The [third correction](tests/small-lists.md) passed: 20 of 20 for $2.60, and 9 of 10 for $0.77. But those requests started with `/forkwing`. With a request that does not name it, the [first of three rounds](tests/twenty-at-once.md) passed |
| 3. No loss of quality | Over all price tests together, at least 100 large tickets each way, Forkwing solves no more than 1 in 100 fewer. No new broken projects | 57 of 60 against 59 of 60. Not met |
| 4. Small lists | At most 1.25 times the price of the agent alone, every list as good | [Passed](tests/small-lists.md), 1.14 times |
| 5. Local models | New tasks, two models, two agents. With Forkwing more solved in total for each model, and no more broken projects than without it | Half done. With [step by step](tests/step-by-step.md) Qwen3 4B solves 25 of 55, and 2 alone, and breaks less. The second model and the second agent are missing |
| 6. Ultracode | The [twenty tickets](tests/ultracode.md), both ways of asking. Forkwing solves at least as many on average for a lower price | **Passed**, with one round of Ultracode: 19 and 19 solved, $2.35 against $7.16 and $15.22 |
| 7. Simpler ways | One plain sentence instead of Forkwing, Haiku alone, and asking the agent for low cost. We say what Forkwing adds to each | Not run |
| 8. Questions from readers | [Two tickets in one file](tests/same-file.md), [three runs instead of one](tests/repeat.md), a comparison with Ultracode | **Done** |
| 9. Every agent, nothing to choose | Claude Code, Codex, OpenCode and Pi, each with a hosted and a local model where it can use one. The user installs Forkwing and types a normal request. It starts by itself and picks the right way: alone, shared out, or step by step for a local model | Starts by itself in Claude Code, and with a local model in Pi and OpenCode, where it is [in test](tests/step-by-step.md). Codex is not tested |

## How we spend the limits

- Local models run on Kaggle, Colab and one Mac. They cost nothing of the Claude limit, so lines 5 and most of 9 go there first.
- Claude tests start with the cheapest one that can fail. The next one starts only if it passed.
- Our tests stop at 80% of a five-hour window and 90% of a week. The owner raised this from 40% on 1 January 2027.
- Codex waits until its owner has credits again.
