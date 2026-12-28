# Think like the user before a new program

In the [second round of the five programs](five-again.md) testers liked the results of Claude Code alone best. They were richer, and all results had faults that show only when somebody uses them in an unexpected way. Forkwing needed less than half the time. So there is room to do more.

## The change

For a new program from a wish, the skill now asks the agent to read [one short guide](../skills/forkwing/references/new-program.md). Before the first line of code it thinks about the person, the real things they bring and what they would miss after a week, and builds at most two of these. When the tests pass, it tries things that clumsy users do.

| What we took from research | Source |
|---|---|
| Writing down what a short wish needs before coding raised the scores on three tests for whole programs: 0.271 to 0.384, 0.451 to 0.543 and 0.012 to 0.273. | [2610.13022](https://arxiv.org/abs/2610.13022) |
| Agents that test web pages find few faults alone, and more with a list from somebody else. So the guide brings the list. | [2603.25226](https://arxiv.org/abs/2603.25226) |

These numbers are from other models and tasks. We found no study that measured if users like extras that they did not ask for.

## The test, rules fixed before the first session

1. Six new wishes, [set 5](../bench/manifests/practical.json), each with 14 checks. An agent that did not know the change wrote them after the first version of the guide was saved. Later changes to the guide come only from a review by an agent that had not seen the wishes. The one who worked them in had read the wishes.
2. Each wish is built once with the new version, once with Forkwing 1.9.0 and once with Claude Code alone. All three start at the same moment on the same computer. Sonnet 5.6 in Claude Code.
3. A session that ends because of a limit of the account or a fault of our program is repeated once, with its partners. Every other result counts.
4. Two testers judge each wish, as in the [last test](five-again.md): random letters, messages without sentences about tests, a ranking of all three with a favourite or "equal".
5. We keep the change only if all of this is true:
   - **Better than before:** in at least 8 of the 12 rankings the new version stands above 1.9.0.
   - **Not less right:** over both testers it meets at least as many checks as 1.9.0.
   - **Still fast:** its total time and its total price are not higher than those of Claude Code alone, and at most 40% higher than those of 1.9.0.
6. We say that it is better than Claude Code alone on these wishes only if it also stands above it in at least 8 of the 12 rankings and meets at least as many checks.
7. For each session we write down whether the agent read the guide.
8. We publish the result in any case, with time and price beside it.

These rules decide whether we keep a change. They prove little: two equal versions would reach 8 of 12 by chance about one time in five, and the two rankings of one wish are not independent.
