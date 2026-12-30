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

**We changed the test before either paid reader ran.** The first plan called for one reading of each of the same 21 results. We found their grades, build receipts and all five requests. The five reference patches applied and we checked imports in the sandbox. All 18 original session diffs are gone. The price limit would also have allowed about two cents per reading, against an estimate of $5 for 21. That plan required four catches in seven and allowed two alarms in 14. We now use the percentage limits below.

This time one reader checks a whole session in one call. We have **no paid result yet**. These are development data. We have seen the grades and worked on many of the same tickets before. Ordinary tickets still get no second reader.

### Which sessions count?

The [runner](../../bench/critic.py) matches the saved diffs and receipts to `next/debt.jsonl` by study, run, mode and ticket. It checks the published grades where available. A ticket is faulty if it missed a hidden test. In `public` and `small` it also counts if it broke old tests. All seven such results have `clean: false` and a positive `left[ticket].broken` count. We exclude `open`, `cut-off` and `broken` folders.

| Source | Sessions | Sessions with faults | Missed tickets | Broke old tests and passed |
|---|---:|---:|---:|---:|
| [final](final-check.jsonl) | 72 | 7 | 7 | Not counted |
| [public](public-check.jsonl) | 12 | 8 | 3 | 5 |
| [first](small-first.jsonl) | 10 | 5 | 7 | 0 |
| [small](small-agents.jsonl) | 8 | 2 | 1 | 2 |
| short/ten, private receipts | 1 | 1 | 1 | 0 |
| Total | 103 | 23 | 19 | 7 |

In `final`, all 216 values of `clean` in the file we read are null. The 209 are tickets that **passed**. That study has no per-ticket `left` counts. Its [separate check](final-check.md) also flagged moved or replaced tests. We use only `passed` there.

We fixed the order before opening the diffs. Sort faulty sessions and fully good sessions separately by the SHA-256 of the UTF-8 text `study/run/mode`, with no newline. Pair the first of each group, then the second, and so on. The [manifest](../../bench/manifests/critic.json) lists all 23 pairs in order, faulty first, with hashes of the order key, original diff and ticket inputs. We use the longest prefix estimated to fit **$8 per reader**, the same pairs for both.

| Sample | Sessions | Faulty results | Good results | Distinct faulty tickets | Claude estimate | Codex estimate |
|---|---:|---:|---:|---:|---:|---:|
| All pairs | 46 | 26 | 245 | 7 | $4.98 | $19.90 |
| First nine pairs | 18 | 9 | 94 | 5 | $1.91 | $7.64 |

Four of the five faulty tickets occur twice. The other occurs once. Six catches could come from just three tickets. This test can rule out a reader on known work. It cannot tell us how often the reader will catch a new fault, or how often faults occur in normal use.

For the estimate we take the JSON size of the requests and diff plus 2,000 bytes for instructions and test counts. We allow three bytes per token, 6,000 more input tokens for the host and 2,000 output tokens per session. Per million uncached input and output tokens we use [$2 and $10 for Sonnet](https://platform.claude.com/docs/en/models/sonnet-5-6/overview) and [$8 and $40 for Astra](https://developers.openai.com/api/docs/models/gpt-6.3-astra). Actual usage can differ. **Even this smaller test looks too expensive per session.** We estimate that 12 Claude readings and 16 Codex readings will exceed their individual limits.

### Rules fixed before the new run

1. Run Sonnet 5.6 in Claude Code and gpt-6.3-astra in Codex once each per session. Start fresh in an empty folder. Give each the requests in project order, the whole diff and the same pytest counts and exit codes for changed test files. Say when there are none. Strip credits, mail addresses and home paths. No tools, project access, agent reports, earlier findings, verdicts or reference fixes.
2. Use the [reader instructions](../../skills/forkwing/references/verification.md). Accept an empty list or at most one Python test per project. Run each on a fresh copy with that project's delivered change. Only a mismatch between the returned JSON value and the expected value raises an alarm. A crash, import error or passing test earns nothing.
3. Repeat each mismatch on a separate copy with the reference fix. An independent reviewer must check that the example tests the requested behavior and shows the same fault. Require a pass on the reference or a blind judge who gives the same required value from just the request and input. Reject hints, ambiguous cases, source inspection, fabricated output and differences in private implementation. A failing grade alone proves no match.
4. Score each host separately. Require **at least 57% true catches** on faulty results (6 of 9) and **at most 14% false alarms** on good results (13 of 94). Even a real fault in a good result counts against the alarm limit. Also report hits and totals for each distinct ticket and the mean of their rates in each group. Match aliases by SWE-bench instance. The 94 good results cover 39 tickets. A ticket can occur in both groups.
5. Every reading must cost at most **20% of that session's build** and take at most **90 seconds per ten tickets** (27 seconds for three). No pooling. Use Claude's receipt and [Codex token rates](../../bench/manifests/codex-check.json). Time runs from the reader call through replay on both copies. Shared input preparation and independent review are separate. Missing receipts, host errors, malformed replies, interruptions and timeouts prevent a pass. Keep every attempt. Stop a host if the next estimate would take its running bill past $8. Reserve the estimate for an unknown charge. A last call can exceed the estimate. A budget stop or total over $8 fails.
6. If either reader fails, leave it out and report the failure here. Passing earns only a fresh test in the new benchmark.

**Decision of 30 December, before the first paid call.** We run only the Claude reader. By our estimate 16 of 18 Codex readings would break the price rule, so $7.64 would buy a failure we can already foresee. 12 Claude readings may break it too. We still pay about $2 to learn whether a reader that must show a failure finds real faults. Its rules and its price limit stay the same. The Codex reader counts as not tested.

**First start, not counted.** All 18 calls ended after 0.2 seconds at no cost, because our runner started Claude Code without the user name and it was not logged in. No model saw a request. We repaired that, kept the empty records in private and started again with the same sessions. The runner now stops if its first call fails.

**The reader fails the rules.** On the second start the first reading did not end within the 90 seconds allowed for ten tickets. A timeout prevents a pass, so we do not add this reader. To learn whether it finds real faults at all, we ran the same sessions once more with five times the time (`CRITIC_SLOW=5`). That run only explores and cannot turn the failure into a pass.

### How to repeat it

Use Python 3.11 on macOS with the private archive under `~/.cache/forkwing-bench/data`, its sibling `repos/ansible` clone and `venvs/ansible`. Use the four studies' `private` folders and `short/private/ten`. The requests and reference patches come from `new/pro.json`, checked against the study manifests and `short/ten.json`. Project code runs only inside the offline macOS sandbox. Its probe must deny both an outside file and a network connection.

`python3.11 -m bench.critic inputs` checks the list and prices without model calls. We ran `python3.11 -m bench.critic dry-run` with fake replies for all 18 sessions. It checked that all 103 changes and 40 reference patches apply. It used real pytest output for the first project (two passed) and placeholders for the rest. We also checked the second project separately (12 passed). On both host paths a toy test passed on the reference and failed on the delivered function. None of these checks measures reader accuracy.

Start the paid reader with one command. Without `--host` both run.

```sh
python3.11 -m bench.critic run --host claude
```

The runner prepares real test summaries before spending. Repeat the command after interruption. It skips reserved calls and keeps interrupted readings in the count. Keep records private in `data/next/critic/`. Give a blind judge only the matching `blind-*.json`. A separate reviewer checks the test and observed values against the request and patches. Nobody approves their own work.

In `review.json`, key each decision by the finding's `id`. Give `valid` as true or false and a short `reason`. Where needed, add the blind judge's exact JSON value as `required`. Run `python3.11 -m bench.critic score` without model calls. Report both counts, per-ticket rates, errors, time and cost for each reader, even if an early result settles the question.

### Why test this

[Independent review, section 5.4](https://arxiv.org/pdf/2610.34577#page=8) compared critics who saw the changes with critics who saw the full work history. The history cost critics 29% to 43% more on the two coding benchmarks. One critic found a missed match by moving a date before an address. That led us to ask for a small example and leave out the builder's reasoning.

[SATISFIX, sections 3 and 4](https://arxiv.org/pdf/2611.16289#page=4) asked agents to name choices and reconsider alternatives against the request. On DeepSWE the full method solved 50.22% against 44.25% for the base agent over four runs. It intervened before coding. Here we borrow one question after coding. Which input separates two readings of the request?
