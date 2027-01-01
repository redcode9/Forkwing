# Test results

We ran all of these tests ourselves, and nobody else has repeated them yet. The programs, raw data and rules are on the [`lab` branch](https://github.com/redcode9/Forkwing/tree/lab). The bad results are there too. [List of tests](https://github.com/redcode9/Forkwing/blob/lab/docs/README.md)

## Known tasks from a public list

20 Ansible tasks from [SWE-bench Pro](https://huggingface.co/datasets/ScaleAI/SWE-bench_Pro). We had seen the tasks during development. Every task had its own copy of the project, and the main model was Sonnet.

| | Rounds | Solved of 20 | Price |
|---|---:|---:|---:|
| **Forkwing, asked to save money** | 3 | 19.0 | **$2.35** |
| Claude Code alone | 3 | 19.7 | $5.29 |
| [Ultracode, asked to save money](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/ultracode.md) | 1 | 19 | $7.16 |
| [Ultracode](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/ultracode.md) | 1 | 19 | $15.22 |
| [Superpowers](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/public-check.md) | 1 | 20 | $4.94 |
| [mattpocock/skills](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/public-check.md) | 1 | 20 | $9.08 |

With more than one round you see the average. [Every round](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/repeat.md) of Forkwing cost less than the cheapest one of Claude Code alone, but in two of three Claude Code alone solved more. Forkwing used Haiku for the tasks and Sonnet for checks and repairs. It also took longer. Our sandbox refused more commands of Ultracode than of the others, so its real price may be lower. If each refused command had cost $0.05, it would still be higher than that of Forkwing.

We have not tested yet how cheap Claude Code alone gets when you ask it to save money.

Forkwing ran with the instructions of 1.12.0 and 1.12.1, when saving money had to be asked for. An earlier candidate of the current version started the cheap model by itself. It solved [20 of 20 for $2.60](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/small-lists.md) in two lists of ten. With [all twenty at once](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/twenty-at-once.md) it also solved 20, for about $4.10, but it ran into our limit of three hours. Three rounds with the final version are not finished.

## New programs

AI testers compared the programs without knowing who had made them.

| Test | Result |
|---|---|
| [12 new requests](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/new-programs.md) | Forkwing preferred over Claude Code alone 17 of 24 times. Two earlier versions had failed this test |
| [12 more, against our own older version](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/whole-wish.md) | 17 faults instead of 29, and preferred 15 of 24 times |
| [Five programs, first round](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/showcase.md) | Forkwing was the fastest and cheapest, but the favourite only once. Claude Code alone was the favourite three times |
| [The same five again](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/five-again.md) | Forkwing was the fastest and cheapest again, with 2 of 10 votes. Claude Code alone got 6 |

## Two tasks in the same file

A reader of our [Reddit post](https://www.reddit.com/r/ClaudeCode/comments/1yy5mu6/20_real_tickets_solved_for_208_instead_of_552/) suggested this test. Two tasks change different functions of one file. Git merges them without a conflict. Does the program still work? We tried eight small lists, once each. [Full test](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/same-file.md)

| | Right | Price |
|---|---:|---:|
| One agent per task, then a merge by Git | 3 of 8 | $2.55 |
| **Forkwing** | 8 of 8 | $2.49 |
| Claude Code alone | 8 of 8 | $1.12 |
| Ultracode | 8 of 8 | $2.89 |

Forkwing gives such tasks to the same agent, and that is what helped. Its final check alone is not enough: on eight merges that we broke on purpose it named two new failures, could not decide two and let four pass. The runs used the instructions of 1.12.1, which started three agents for six of the eight lists. For lists this small, one agent alone was just as good and cost less than half.

## Finding broken changes

In [our own examples](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/check-patches.md) the checker caught 20 of 30 broken changes and raised no false alarm on 30 good ones.

| Language | Caught |
|---|---:|
| Python | 9 of 10 |
| JavaScript | 9 of 10 |
| Go | 2 of 10 |

## Starting by itself

In Claude Code, Forkwing [loaded in 48 of 48 sessions](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/activation-rate.md) with work for it, and in none of 48 with one clear change or a question. With many other skills installed, Claude Code can hide its description. Then type `/forkwing`.

## Models on your own computer

**A small model gets much more done with a list.** Forkwing gives it one task at a time, runs the tests after each and takes back what fails them. This is experimental. We gave Qwen3 4B 55 small tickets in Pi on a Mac:

| | Solved | Lists with old code broken | Minutes |
|---|---:|---:|---:|
| Pi alone | 2 of 55 | 3 of 8 | 75 |
| With Forkwing | **25 of 55** | 1 of 8 | 154 |

It takes twice as long, and more than half of the tickets were still not solved. We started the guided way with its command and with an earlier version of it. In the first round Pi alone solved 18 and Forkwing 25, but we had told Pi a context that was too small. So the results of Pi alone vary a lot. Read what the model changed: in both rounds together Forkwing called 72 tickets done, and 41 of them were right. [Both rounds](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/step-by-step.md)

In OpenCode we installed Forkwing and asked as usual, without its name. It started by itself. After six of eight lists we published this version, so these are the lists that were finished:

| | Solved | Lists with old code broken | Minutes |
|---|---:|---:|---:|
| OpenCode alone | 2 of 33 | 0 of 6 | 27 |
| With Forkwing | **22 of 33** | 1 of 6 | 133 |

**It can still break your program.** In one list something stopped working that no test in the project covered. Our rule for this test was that Forkwing may not break more than the agent alone, so it does not pass so far. Commit your work first. We have not tested a second model this way. After these tests we changed when it starts and how it saves what it takes back.

**One request at a time: not shown.** For a single request Forkwing has only a relay between the agent and the model. One model [solved 19 of 40 runs](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/local-relay.md) with it and 17 without. Four runs with it broke working code, and none did without it. Another model solved 15 of 15 both ways with an earlier version.

## Other agents

Nearly all paid tests ran in Claude Code. We have [tried Codex, OpenCode and Pi](https://github.com/redcode9/Forkwing/blob/lab/docs/compatibility.md), but we can't promise the same numbers there. We have not tested the current version in Codex.
