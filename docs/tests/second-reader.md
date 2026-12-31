# Does a second reader find misread tickets?

**Result:** not well enough. Forkwing gets no second reader for ordinary tickets.

The plan for more care (FW-39 in the [backlog](../older/backlog.md)) had two parts. The first was a script that finds new tests which also pass without the change. Before writing it we looked at 260 graded tickets from our saved sessions, of which seven were not solved.

| Signal | Solved, 253 | Not solved, 7 |
|---|---:|---:|
| All new tests also pass without the change | 0 | 0 |
| At least one new test also passes without the change | 86 | 2 |
| At least one new test contradicts the reference fix | 170 | 6 |

**So we do not write that script.** The strong form never happens, and the weak form would warn on 86 good results to find two bad ones. The third row cannot be used as a signal either, because it needs the reference fix. It does show that the agents of most failed tickets tested something other than the ticket wanted.

So the question for the second part is: does a fresh reader, who sees only the ticket and the change, notice this?

## Rules, fixed before any run

1. The reader is Sonnet 5.6 in Claude Code. It gets the ticket, the change and the project, and no verdict. [`bench/second_reader.py`](../../bench/second_reader.py) holds the exact request.
2. It reads all seven unsolved results and 14 solved ones, once each, in shuffled order. Solved results of the same tickets come first. We expect about $5.
3. An unsolved result counts as found only if a finding names the cause of a failing hidden test. A separate agent that did not write the reader decides this with the reference fix and the tests.
4. A solved result counts as a false alarm if there is any finding. Some of these findings may be right, because hidden tests do not cover everything. We report them but do not subtract them.
5. We go on with the second reader only if it finds at least four of the seven and raises a false alarm on at most three of the 14.
6. The seven results come from five tickets of Ansible. This is a development test and no proof.

## Result: too many false alarms

21 readings on 24 December 2026, for $3.09.

| | Results | With a finding |
|---|---:|---:|
| Not solved | 7 | 4 |
| Solved | 14 | 8 |

**Rule 5 fails.** The reader raised a false alarm on eight of 14 solved results, and three were allowed. It said nothing about three of the seven unsolved ones, so it could have found four at most. The share with a finding is the same in both groups, 57%. Because the rule had already failed, no separate agent checked whether the four findings name the real cause.

Some findings on solved results may be real mistakes that the hidden tests do not cover. For one ticket three readings described the same fault in different solutions. We did not check them. So this test does not say that reviews are useless. It says that the reader cannot tell a failed ticket from a solved one, and that acting on its findings would mean extra work on more than half of the good results.

The [records](second-reader.jsonl) hold the number of findings for each reading. The findings themselves quote tickets and are not published.

**What stays.** For work that is hard to undo, or for security and money without a clear specification, the skill still points to [verification.md](../../skills/forkwing/references/verification.md). This test did not cover such work.

## Can the reader show a failure?

**No.** On 30 December 2026 we tried a stricter reader. It reads all changes of a session once and may report a fault only with a small test that really fails. It found at most one of nine faulty results and raised 26 false alarms on 94 good ones. It stays out of Forkwing.

| Rule, fixed before the run | Needed | Result |
|---|---:|---:|
| Faults found | 57% (6 of 9) | at most 1 of 9 |
| False alarms on good results | at most 14% (13 of 94) | 28% (26 of 94) |
| Time for ten tickets | at most 90 seconds | too slow in 16 of 18 sessions |

- **Data.** 18 saved sessions with 103 ticket results of earlier tests, the first nine of 23 pairs in the order of a fixed hash. Each pair has one session with a fault and one without. Four of the five faulty tickets occur twice. We knew these tickets, so this can rule a reader out and prove nothing more.
- **Reader.** Sonnet 5.6 in Claude Code, without tools, with the requests, the whole change and the test output. Each small test ran on a copy with the change and on a copy with the reference fix, in a sandbox without a network.
- **What it reported.** 27 of its small tests failed on the change. We ran those again with the reference fix: 14 gave the same value there, six another wrong value, four stopped with an error, one gave no result and two passed. Those two are on results that the hidden tests accept. Ten more tests were not valid, and two sessions had an error.
- **By ticket.** Confirmed faults: none on the five faulty tickets. False alarms: 26% on average over the 39 good ones. The one possible catch was not confirmed.
- **Cost.** $4.67 for 18 readings, 19% of what the sessions had cost to build. 12 of 18 readings were above their own limit of 20%.

**What did not go to plan.** The first plan needed 18 old changes that are gone, so we chose other saved sessions before any paid call. A first start did not reach the model, because our runner was not logged in. On the second start the first reading ran out of time, which already failed the rules. The table comes from one more run with five times the time, to see if the idea is worth another try. We did not check whether some alarms are real faults outside the hidden tests. We did not run the planned Codex reader, because we expected 16 of its 18 readings to cost more than their limit.

The runner and its instructions are in commit `96c4a92`.

### Why test this

[Independent review, section 5.4](https://arxiv.org/pdf/2610.34577#page=8) compared critics who saw the changes with critics who saw the full work history. The history cost critics 29% to 43% more on the two coding benchmarks. One critic found a missed match by moving a date before an address. That led us to ask for a small example and leave out the builder's reasoning.

[SATISFIX, sections 3 and 4](https://arxiv.org/pdf/2611.16289#page=4) asked agents to name choices and reconsider alternatives against the request. On DeepSWE the full method solved 50.22% against 44.25% for the base agent over four runs. It intervened before coding. Here we borrow one question after coding. Which input separates two readings of the request?
