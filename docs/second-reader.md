# Does a second reader find misread tickets?

The [plan for more care](backlog.md) has two parts. The first was a script that finds new tests which also pass without the change. Before writing it we looked at 260 graded tickets from our saved sessions, of which seven were not solved.

| Signal | Solved, 253 | Not solved, 7 |
|---|---:|---:|
| All new tests also pass without the change | 0 | 0 |
| At least one new test also passes without the change | 86 | 2 |
| At least one new test contradicts the reference fix | 170 | 6 |

**So we do not write that script.** The strong form never happens, and the weak form would warn on 86 good results to find two bad ones. The third row cannot be used as a signal either, because it needs the reference fix. It does show that the agents of most failed tickets tested something other than the ticket wanted.

So the question for the second part is: does a fresh reader, who sees only the ticket and the change, notice this?

## Rules, fixed before any run

1. The reader is Sonnet 5.6 in Claude Code. It gets the ticket, the change and the project, and no verdict. [`bench/second_reader.py`](../bench/second_reader.py) holds the exact request.
2. It reads all seven unsolved results and 14 solved ones, once each, in shuffled order. Solved results of the same tickets come first. We expect about $5.
3. An unsolved result counts as found only if a finding names the cause of a failing hidden test. A separate agent that did not write the reader decides this with the reference fix and the tests.
4. A solved result counts as a false alarm if there is any finding. Some of these findings may be right, because hidden tests do not cover everything. We report them but do not subtract them.
5. We go on with the second reader only if it finds at least four of the seven and raises a false alarm on at most three of the 14.
6. The seven results come from five tickets of Ansible. This is a development test and no proof.
