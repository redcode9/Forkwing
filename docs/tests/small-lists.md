# Small lists without extra agents

In the test on [one shared file](same-file.md) Forkwing started three agents for four tiny tickets in 6 of 8 lists. It cost 2.2 times as much as Claude Code alone, for the same result. The new instructions (`af9a4ec`) tell the lead to do up to five small tasks itself, one after the other. Six or more tasks, or two long ones, are still shared out.

**The first correction failed its test.** We ran 48 sessions on 31 December 2026. Every list ended right in every way, so only the price differs.

| Way | Right | Price | Agents started |
|---|---:|---:|---:|
| Claude Code alone | 16 of 16 | $2.61 | 0 |
| Forkwing 1.12.1 | 16 of 16 | $4.86 | 33 |
| Forkwing, first correction | 16 of 16 | $3.74 | 15 |

It cost 1.43 times as much as Claude Code alone, and we had allowed 1.25. It cost 0.77 times as much as 1.12.1, and we had allowed 0.75.

| Lists | Claude Code alone | Forkwing 1.12.1 | First correction |
|---|---:|---:|---:|
| Three to five tickets | $1.86 | $3.09 | $1.99 |
| Eight tickets | $0.75 | $1.77 | $1.75 |

We had chosen the wrong measure. With up to five tickets the lead now worked alone and cost 7% more than Claude Code alone. With eight tiny tickets it still started five agents in three of four sessions. The size of the tasks matters, not their number.

[Every session](small-lists.jsonl) · [All lists](../../bench/fixtures/small-lists) · [Program](../../bench/small_lists.py)

## Rules, fixed before the lists were finished

1. Eight new small projects with lists of three to eight tickets, six in Python and two in JavaScript. An agent that did not see our instructions writes them. Every ticket has a hidden test, and one more hidden test covers old behaviour that must survive.
2. Three ways, two rounds each, Sonnet 5.6 in Claude Code: Claude Code alone, Forkwing with the old instructions (1.12.1) and Forkwing with the new ones. Same words, same limits.
3. A list is right if all of its hidden tests pass.
4. The new instructions stay only if all of this is true:
   - over both rounds they get at most one list less right than each of the other two ways;
   - they cost at most 1.25 times as much as Claude Code alone;
   - they cost at most 0.75 times as much as the old instructions.
5. After that, one round of the [twenty larger tickets](public-check.md) at low cost with the new instructions must solve at least 18 and stay within the prices that the old instructions had there ($1.77 to $2.72, or the highest price of the [repeated runs](repeat.md)).
6. Every run counts. Only a session that ends at the limit of the account or by a fault of our program runs again. We publish all of it. If a rule fails, the old instructions stay until a better change passes with other new lists.

The eight lists were finished and closed before the first session. A second agent found two hidden tests unfair (list 4 asked for a copied record, list 8 for an exact decimal number). We repaired both before the first session. Checksum of all files of the lists: `5d00612b95e7e4029478ed522516088ad0b2dc04f666d9176a39c098ee4e21bc`.

## Second correction, rules fixed before its first session

The lead now does small tasks itself, however many there are, and shares out only long ones. A [study of our saved sessions](repeat.md) led to three more changes, and we test them all together (`679724b`) to save sessions:

- Long tasks go to the small model of the host by themselves. Until now the user had to ask for low cost.
- The lead reads the changed logic once with less text around it. In the $2.08 run about 38% of the money of the lead went into reading changes, but all five repairs of the program came from it.
- If one change uses what another one alters, one test must check both together.

We test it with eight other new lists of three to twelve small tickets, written and checked in the same way. Rules 2, 3, 4 and 6 stay as they are. Rule 5 changes, because low cost is now the normal way: one round of the twenty larger tickets **without** the sentence about low cost must be shared out among small-model agents, solve at least 18 and cost at most $2.72.

We also run the eight lists once in Codex 0.180 with GPT-6.3 Astra. Its log leaves out the tokens of agents that it starts. So we only ask whether every list is right and whether the new instructions start no agent there. This run decides nothing about the price.

The eight lists were finished before the first session of this round. A second agent read all 55 tickets and 63 hidden tests and found eight tests in five lists too strict, for example because they refused a tuple, a `Decimal` or a dictionary without a prototype. We repaired those tests and changed no ticket. Checksum of all files, made as `find case-* -type f | LC_ALL=C sort | xargs shasum -a 256 | shasum -a 256`: `4c3afe724f7df851193b42443039f3e0ab722fdeb56ef93e211b4a6a3631ccda`.

In Codex every list runs once each way, 24 sessions with GPT-6.3 Astra at medium effort. A session that shows a path of the hidden files in its log is reported as a leak and does not count as right.

**Change before the first Claude session.** A reviewer found that the instructions of `679724b` were 215 bytes too long together with the reminder for Claude Code, and that two sentences contradicted each other for agents that work alone. We repaired both in `943d7b9`. All Claude sessions use that version. The Codex sessions had already started, so they show `679724b`.

## Result in Claude Code

48 sessions with Sonnet 5.6 on 1 January 2027, each list twice each way. Forkwing used the instructions of `943d7b9`. [All sessions](small-lists-2.jsonl) · [All lists](../../bench/fixtures/small-lists-2)

| Way | Right | Price | Agents started | Seconds |
|---|---:|---:|---:|---:|
| Claude Code alone | 16 of 16 | $2.30 | 0 | 588 |
| Forkwing 1.12.1 | 16 of 16 | $4.52 | 24 | 769 |
| Forkwing, second correction | 16 of 16 | **$2.63** | **0** | 635 |

**The second correction passed rules 2 to 4.** It cost 1.14 times as much as Claude Code alone (we had allowed 1.25) and 0.58 times as much as 1.12.1 (we had allowed 0.75).

For lists this small Claude Code alone is still the cheapest, and every way got every list right. So Forkwing brought nothing here that we could measure. It only costs much less than before.

**It failed rule 5.** One round of the twenty larger tickets without the sentence about low cost, also with `943d7b9`. [Both sessions](large-without-request.jsonl)

| | Needed | Measured |
|---|---:|---:|
| Solved | at least 18 | 20 (all 20 clean) |
| Shared out among small-model agents | yes | **no, 0 agents** |
| Price | at most $2.72 | **$5.44** |

The lead did all twenty itself. It wrote "each is small enough, and that keeps the cost down". The quality was as good as it can be, but the price was that of Claude Code alone ($5.29 on average). Our instructions did not say when a task is long.

## Third correction, rules fixed before its first session

The texts of our small tickets have two to five lines. Those of the larger ones have 19 to 176. So the instructions (`5c03bd0`) now say: a task is long if its text has more than ten lines or a person would need over an hour. Two or more independent long tasks are shared out, even if the lead could do them itself, because the small model is cheaper.

We found this sign in the same tickets that we use in test A. So test A can only show that the lead follows it. Tests B and C use other lists. Each test starts only if the one before it passed. All sessions use Sonnet 5.6 and nobody asks for low cost.

- **A. The twenty larger tickets, one round.** As in rule 5: both lists are shared out among small-model agents, at least 18 solved, at most $2.72.
- **B. The eight lists of our first round, one round.** There the first correction still started agents. At most one of the eight sessions may start an agent, at most one list may end wrong, and the total may be at most 1.25 times half of what Claude Code alone cost for two rounds there ($2.61 / 2 × 1.25 = $1.63).
- **C. Ten other large Ansible tickets, one round, Claude Code alone and Forkwing.** A fixed seed drew them from the twelve that are not among the twenty ([list](../../bench/manifests/ten-others.json)). Earlier tests of Forkwing used some of them, but not this study. Forkwing may solve at most one fewer and cost at most 0.75 times as much.

If one test fails, 1.12.2 goes out without the new instructions or waits for a better change. We publish all of it.

### Results

**A passed.** [Both sessions](third-a.jsonl) Nobody asked for low cost, and both lists were shared out among ten small-model agents each.

| Twenty larger tickets | Solved | Clean | Price |
|---|---:|---:|---:|
| List 1 | 10 | 10 | $0.87 |
| List 2 | 10 | 10 | $1.72 |
| Both | **20** | **20** | **$2.60** |

Claude Code alone cost $5.29 on average over three runs and solved 19.7. This is one run of Forkwing, on the tickets from which we took the rule.

**B passed.** [All eight sessions](third-b.jsonl) 8 of 8 lists right, no agent started, $1.20 in total. We had allowed $1.63.

**C passed.** [Both sessions](third-c.jsonl)

| Ten other large tickets | Solved | Clean | Price | Minutes |
|---|---:|---:|---:|---:|
| Claude Code alone | 10 | 10 | $1.84 | 11.0 |
| Forkwing | 9 | 10 | **$0.77** | 10.7 |

Forkwing cost 0.42 times as much. We had allowed 0.75, and one ticket fewer. All three tests passed, so the third correction stays.

## What the missed tickets have in common

We ran the hidden tests of three missed kinds of tickets again and read the errors. Each time the agent had done more than the ticket asked:

- `c1f2df47538b884a` (test C): after creating a route it checked once more that the route exists, and failed if not. Of 118 files with such a function next to it, 107 have no such check.
- `a1569ea4ca6af548` ([repeated runs](repeat.md)): one command more than the test allows.
- `cd9c4eb5a6b2bfaf` (repeated runs, twice): an optional argument that the test did not expect.

So the rules for agents (`b98ffbb`) now say: if the project has something similar, do it the same way, and add no check, call, argument or option that nobody asked for.

**Rules, fixed before the first session with `b98ffbb`.** Two rounds of all thirty large tickets, without a request for low cost. The change stays if Forkwing solves at least 59 of 60 and costs at most $3.50 for each round on average (the round with `5c03bd0` cost $3.37 and solved 29 of 30). We know these tickets, and we took the change from them. So this only shows whether it helps here. New tickets follow.

**Result: failed, we took the sentence out again.** [Five sessions](fourth.jsonl)

| | Solved | Clean | Price |
|---|---:|---:|---:|
| Round 1, thirty tickets | 29 | 30 | $3.57 |
| Round 2, first twenty tickets | 19 | 20 | $2.79 |

We stopped there, because 59 of 60 was no longer possible. Both misses are `cd9c4eb5a6b2bfaf`. The new code does what the ticket says, but it gives a helper a second argument, and the replaced helper in the hidden test takes only one. We count it as missed. The tickets `c1f2df47538b884a` and `a1569ea4ca6af548` were solved each time they ran.

## Result in Codex, first round

24 sessions with GPT-6.3 Astra at medium effort on 31 December 2026, each list once. [All sessions](small-lists-codex.jsonl)

| | Lists right | Tokens | Seconds | Agents started |
|---|---:|---:|---:|---:|
| Codex alone | 8 of 8 | 577,741 | 326 | 0 |
| Forkwing 1.12.1 | 8 of 8 | 1,943,457 | 785 | 14 |
| Forkwing with the new instructions (`679724b`) | 8 of 8 | 682,433 | 321 | 0 |

The new instructions start no agent for these lists. They use 18% more tokens than Codex alone and about a third of the tokens of 1.12.1. The log leaves out the tokens of started agents, so the number for 1.12.1 is too low rather than too high. No session read a path of the hidden files. Eight small lists with every result right cannot show a difference in quality.

We repeat the 24 sessions with the repaired instructions of `943d7b9`. This was decided after we saw the first round. We publish it whatever comes out.

**The second round stopped early.** Our Codex credits ran out after 7 of 24 sessions, all right. Only 2 lists ran all three ways. There the repaired instructions of `943d7b9` used 177,982 tokens, Codex alone 126,870 and Forkwing 1.12.1 424,243. That is too little for a conclusion. [Sessions](small-lists-codex-2.jsonl)
