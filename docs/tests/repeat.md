# How much does the same test move by itself?

A reader of our [post on Reddit](https://www.reddit.com/r/ClaudeCode/comments/1yy5mu6/20_real_tickets_solved_for_208_instead_of_552/) asked this. We compared one run of Claude Code alone with one run of Forkwing at low cost on [twenty public tickets](public-check.md). A difference of one ticket can be chance.

## Rules, fixed before the first session

1. We repeat both ways twice on the same twenty tickets, with the same words, model (Sonnet 5.6), limits and hidden tests. Forkwing has the instructions of 1.12.1. Together with the published runs that makes three runs for each way.
2. Two sessions run side by side, so we do not compare time.
3. Every run counts. Only a session that ends at the limit of the account runs again.
4. We publish solved tickets, broken projects and price of each run, and the average of the three.
5. "Half the price" stays only if the average of Forkwing is at most half of the average of Claude Code alone, and Forkwing solves on average at most one ticket less. Otherwise we correct the README, the results page and the post.
6. We add three simpler ways. *Changed before their first counted session, because our account has a limit:* one round each, and two more only for a way that solves at least 18 tickets and costs at most 1.25 times the average of Forkwing at low cost. We had planned three rounds for all. An outside reviewer pointed out that only Forkwing had been asked to save money. We added them before their first session.
   - *Claude Code alone, asked for low cost:* the same list with the same extra sentence that Forkwing gets.
   - *Haiku alone:* the plain list, with Haiku 5.5 as the only model.
   - *One sentence instead of Forkwing:* Claude Code alone with the sentence "Plan the work yourself, give each ticket to a Haiku agent, then check all results and repair what is wrong."
7. "Forkwing saves money" needs a lower average price than Claude Code alone with the same request for low cost, and on average at most one ticket less solved. If one of the simpler ways is as cheap and solves as much, we write that and say what else, if anything, Forkwing adds.
8. We make no claim about who solves more tickets unless every run of one way is better than every run of the other.

## Result of the repeated runs

Eight new sessions, all finished. [All of them](repeat.jsonl) · First runs: [public-check.md](public-check.md)

| 20 tickets, Sonnet 5.6 | First run | Second | Third | Average |
|---|---:|---:|---:|---:|
| Claude Code alone, price | $5.52 | $4.75 | $5.60 | **$5.29** |
| Forkwing at low cost, price | $2.08 | $2.38 | $2.60 | **$2.35** |
| Claude Code alone, solved | 19 | 20 | 20 | 19.7 |
| Forkwing at low cost, solved | 20 | 18 | 19 | 19.0 |
| Claude Code alone, clean | 19 | 19 | 20 | 19.3 |
| Forkwing at low cost, clean | 20 | 20 | 20 | 20.0 |

- **"Half the price" stays (rule 5).** Forkwing cost 44% of what Claude Code alone cost, and it solved 0.7 tickets fewer on average. The dearest run of Forkwing cost less than the cheapest run of Claude Code alone.
- **The reader was right about the 20 against 19.** In both new rounds Claude Code alone solved more. Neither way won every run, so we claim nothing about who solves more (rule 8).
- One ticket (`ansible-cd9c4eb5a6b2bfaf`) failed in both new rounds of Forkwing, and never in those of Claude Code alone. We read both answers and ran the hidden test again. The test replaces `get_file_content` with a function that takes one argument. Both answers also passed the optional default value, so the call failed inside the test. We found no difference from the ticket in the code itself. Both still count as not solved, because we do not change tests or results afterwards.
- "First run" of Forkwing is the published $2.08 run. Two earlier low-cost runs with other versions of the instructions cost $1.77 and $2.72 and solved 19 each. With them the average is $2.31 and 19 solved.
- In the new rounds Forkwing also took longer, 72 and 48 minutes against 31 and 27. Two sessions ran side by side, so these times are rough.

Still open: rule 6 and 7, the simpler ways. Until then we do not know how much of the saving a plain request for low cost would bring without Forkwing.
