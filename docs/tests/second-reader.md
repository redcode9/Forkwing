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

**Blocked before the first paid run.** We found all 21 verdicts, the build receipts and all five requests and reference fixes. The 18 original session diffs are missing from the archive we checked. Three sessions each supplied two readings. The folder called `final` holds a later test with groups of three. Its patches cannot replace the originals.

We ran a free check with a fake reader. On each host path the runner caught a toy function that added two instead of doubling, then passed the same test on the correction. We also applied each reference patch to its recorded base and checked imports in the sandbox. These checks tell us nothing about the reader's accuracy. Ordinary tickets still get no second reader.

### Rules fixed before the new run

1. Replay [the same 21 results](second-reader.jsonl) in their recorded order. These are **development data**. We have already seen the results. Run Sonnet 5.6 in Claude Code and gpt-6.3-astra in Codex once each. Score them separately. Both must pass to earn a fresh test in the new benchmark. If either fails, leave the reader out and report the failure here.
2. Start a fresh session in an empty folder for each reading. Give it only the request, the ticket's diff and a summary from running pytest on the changed test files. Say when there are none. No project access, agent report, earlier finding, verdict or reference. The [runner](../../bench/critic.py) takes the reader's words from [the guide for risky changes](../../skills/forkwing/references/verification.md).
3. Accept silence or one Python test with literal input and an expected value. Run it on a clean copy with the delivered change. The runner compares the returned value with the expected one. Only a mismatch raises an alarm. A crash, import error or passing test earns nothing. Keep every attempt, including errors and timeouts.
4. Repeat a mismatch on a separate copy with the reference fix. A catch needs an independent check that the test exercises the requested behavior and the same test passes on the reference. If the reference does not settle it, a blind judge must independently give the same required value from just the request and input. Reject ambiguous cases, source inspection, fabricated output and differences in private implementation. The old verdict alone proves no match.
5. Require **at least 4 true catches in 7 unsolved results** and **at most 2 alarms in 14 solved results**. As before, even a real fault in a solved result counts against the alarm limit.
6. Each reading must cost at most **20% of its build** and take at most **90 seconds**. The build receipt covers ten tickets. Give each a tenth of the bill. The 21 allowances total about $0.35 per reader. No pooling. Use Claude's reported price and [Codex token rates](../../bench/manifests/codex-check.json). Time runs from the reader call through replay on both copies. Preparing the shared inputs and later human review are separate. A missing receipt, host error, malformed answer or timeout prevents a pass.

### How to repeat it

Use Python 3.11 on macOS with the private archive under `~/.cache/forkwing-bench/data`, its sibling `repos/ansible` clone and `venvs/ansible`. Project code runs only in the offline macOS sandbox. The isolation check must deny a file outside the copy and a network connection.

Run `python3.11 -m bench.critic inputs` to list missing files. Restore the original group diffs under `data/next/critic-input/` using the listed paths. Check them for personal data before use. The three folders `backlog`, `backlog2` and `final` correspond to [set one](backlog-check.jsonl), [set two](backlog-check-2.jsonl) and [set three](backlog-check-3.jsonl). Ticket order gives the project number. The runner matches `data/new/pro.json` by instance and checks the base revision and request hash against the trap and final check manifests.

`python3.11 -m bench.critic dry-run` uses only the toy change. After restoration, start both paid readers with one command. Allow about $5 each. This estimate exceeds the pass limits.

```sh
python3.11 -m bench.critic run
```

The same command skips reserved readings after interruption. Keep the records private in `data/next/critic/`. Give a blind judge only the matching `blind-*.json` file. Discard a judgment if the input contains hints. Have a separate reviewer check the test and observed values against the original request and patches. Nobody approves their own work.

In `review.json`, key each decision by the reading's `id`. Give `valid` as true or false and a short `reason`. Where needed, add the blind judge's exact JSON value as `required`. Run `python3.11 -m bench.critic score` without model calls. Report both counts, errors, time and cost for each reader, even if an early result already settles the question.

### Why test this

[Independent review, section 5.4](https://arxiv.org/pdf/2610.34577#page=8) compared critics who saw the changes with critics who saw the full work history. The history cost critics 29% to 43% more on the two coding benchmarks. One critic found a missed match by moving a date before an address. That led us to ask for a small example and leave out the builder's reasoning.

[SATISFIX, sections 3 and 4](https://arxiv.org/pdf/2611.16289#page=4) asked agents to name choices and reconsider alternatives against the request. On DeepSWE the full method solved 50.22% against 44.25% for the base agent over four runs. It intervened before coding. Here we borrow one question after coding. Which input separates two readings of the request?
