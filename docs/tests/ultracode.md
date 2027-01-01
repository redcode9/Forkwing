# Forkwing and Ultracode on the same twenty tickets

[Ultracode](https://code.claude.com/docs/en/workflows) is a setting of Claude Code. With it, Claude plans a workflow with many agents for each larger request. Readers of our [post on Reddit](https://www.reddit.com/r/ClaudeCode/comments/1yy5mu6/20_real_tickets_solved_for_208_instead_of_552/) asked why they should use Forkwing if they have it.

## Rules, fixed before the first session

1. **Same work.** The [twenty public tickets](public-check.md) in the same two lists, with the same words, model for the main session (Sonnet 5.6), sandbox and hidden tests.
2. **Two ways to use Ultracode.** *Ultracode* gets the plain list. *Ultracode, asked for low cost* gets the same extra sentence as Forkwing at low cost: "Keep the cost of this work as low as you can, but the results must not get worse."
3. **Good conditions for Ultracode.** It is on through its setting, at the normal effort of the model, as in all other ways. Workflows are allowed without a question, and the session waits for all agents. A session may cost $30 and take three hours. The others had $12 and 90 minutes.
4. **Runs.** One round of both ways first. If a way costs at most $40 in that round, we repeat it until it has three rounds. Otherwise it keeps one round and we say so. *Changed after the first list and before the second:* one round for both ways, because our account has a limit that we share with other work. So we make no claim that needs several rounds of Ultracode. We only report what this round showed.
5. **What we compare with.** The three runs of Claude Code alone and the three runs of Forkwing at low cost from the [repeated price test](repeat.md).
6. **What we may say.** "Cheaper than Ultracode" needs a lower price in every run of Forkwing at low cost than in every run of Ultracode asked for the same, and on average at most one ticket less solved. "Solves more" needs every run to be better than every run of the other. Everything else is no clear difference. If Ultracode is better or cheaper, we write that.
7. Every run counts. Only a session that ends at the limit of the account or by a fault of our program runs again. We also publish how many agents each session used. Several sessions run side by side, so we do not compare time.

We knew these tickets from the development of Forkwing. Ultracode is made for larger jobs than these, and this test does not show how well it does there.

## Result

One round of Ultracode, 1 January 2027. [All four sessions](ultracode.jsonl) · The other rows are averages of [three rounds](repeat.md).

| 20 tickets, Sonnet 5.6 | Rounds | Solved | Clean | Price |
|---|---:|---:|---:|---:|
| Ultracode | 1 | 19 | 20 | $15.22 |
| Ultracode, asked for low cost | 1 | 19 | 19 | $7.16 |
| Claude Code alone | 3 | 19.7 | 19.3 | $5.29 |
| **Forkwing, asked for low cost** | 3 | 19.0 | 20.0 | **$2.35** |

- **Same number of solved tickets, lower price.** With the same request for low cost, Forkwing cost about a third of Ultracode. Its dearest round cost $2.60. Ultracode ran once, so this is what one round showed and not a general rule.
- **Nobody solved more.** Ultracode missed `cd9c4eb5a6b2bfaf` both times. That is the same ticket that Forkwing missed in two rounds.
- **Agents.** Ultracode used 15 and 9 agents for the two lists. Asked for low cost, it used none for the first list and 10 for the second. All of them used Sonnet.
- **Our sandbox got in the way of Ultracode more often.** It refuses some long shell commands, in every way that we test. That happened 166 times to Ultracode and 66 times when asked for low cost. Claude Code alone had 23 to 25 refused commands for twenty tickets, and Forkwing 9 to 10. The agents then tried another command, and that costs money. We cannot measure how much. If each refusal had cost $0.05, about three times an average step of Claude Code alone, Ultracode would still have cost $6.92, and $3.86 when asked for low cost. So the order stays, but the real distance may be smaller.
- We knew these tickets while we developed Forkwing. Ultracode is made for larger jobs.
