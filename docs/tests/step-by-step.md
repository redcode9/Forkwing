# Does a small local model do more if the program leads it?

Our relay reminds a small model to test and repair its work. That was [not enough](three-notes.md): the model ended with broken projects anyway. So now a program does the organizing (`skills/forkwing/scripts/steps.py`, commit `6d8e1a9`):

1. It gives the agent one ticket at a time, each in a fresh session.
2. After each ticket it runs the tests, also those of other files that use the change, and the old tests as they were.
3. If something new fails, the agent gets one session to repair it.
4. If it still fails, the program first takes out only the new tests of the agent. If old tests fail too, it puts all files back as they were before this ticket and saves the change as a patch.

## Development

Three lists from [our first set](../../bench/fixtures/small-lists), once each way, Qwen3 4B (Q4_K_M) in Pi 1.11.0 on a Mac. [Sessions](step-by-step-development.jsonl)

| | Tickets solved | Lists with old behaviour broken | Lists whose own tests fail |
|---|---:|---:|---:|
| Pi alone, whole list in one session | 6 of 11 | 1 of 3 | 2 of 3 |
| Step by step | 9 of 11 | 0 of 3 | 0 of 3 |

An earlier try of one list solved 3 of 3. It was slow because of a fault in our sandbox, and it does not count.

## Rules, fixed before the first counted session

- The eight lists of [the second set](../../bench/fixtures/small-lists-2), 55 tickets. Nobody used them to build this program. The same model, agent and words as above, and the same total time for both ways (420 seconds for each ticket). One round, and the order of the two ways alternates.
- Step by step stays if it solves at least six tickets more, breaks old behaviour in no more lists, and leaves failing tests in no more lists.
- We show the time, but other tests run on the Mac too, so it decides nothing.
- If it passes, a stronger model (Ornith 9B) repeats it on a free Colab, and then other tickets and other agents follow. We publish it whatever comes out.

Run it with [bench/local_lists.py](../../bench/local_lists.py).

## Result of the first round

[All 16 sessions](step-by-step-1.jsonl)

| Qwen3 4B, 55 tickets | Solved | Lists with old behaviour broken | Lists whose own tests fail | Minutes |
|---|---:|---:|---:|---:|
| Pi alone | 18 | 2 of 8 | 7 of 8 | 44 |
| Step by step | **25** | 2 of 8 | **0 of 8** | 163 |

It passes our three conditions. **But this round was not fair to Pi alone, so we do not use it as proof.** Our setup told Pi that the model has a context of 16,384 tokens. The server had 32,768. In six of eight lists the one long session filled that context and ended early (`"stopReason":"length"`). Forkwing uses 16,384 too, but it starts with an empty context for each ticket and also repairs how Pi frees space in such a small one. So this hurt Pi alone more. We saw this only after the round.

It also took almost four times as long, and in list 7 Pi alone was far better (9 of 10 against 4).

## Second round, rules fixed before its first session

The same lists, program (`6d8e1a9`), model and three conditions, with `--round 2 --window 32768`. Pi alone now gets all 32,768 tokens. Forkwing keeps its own 16,384, because the program stays the same. This round decides, whatever it shows.

**Passed.** [All 16 sessions](step-by-step-2.jsonl)

| Qwen3 4B, 55 tickets | Solved | Lists with old behaviour broken | Lists whose own tests fail | Minutes |
|---|---:|---:|---:|---:|
| Pi alone | 2 | 3 of 8 | 7 of 8 | 75 |
| Step by step | **25** | **1 of 8** | **0 of 8** | 154 |

No session ended because its context was full. Pi alone solved 18 in the first round and 2 in this one. That looked like a fault in our test, so we [repeated two lists](step-by-step-look.jsonl) of Pi alone and kept the code. They solved 0 of 10 and 1 of 12. In list 7 the model looked for `src/cards.mjs`, did not find it, and wrote new files in a new folder `src/`. The real files stayed as they were. So the result is real, and these two sessions do not count.

What we can say: on these lists this small model solved 25 of 55 with Forkwing in both rounds, and 18 and 2 alone. What we cannot say: that it is good enough to leave alone. It missed more than half of the tickets and needed twice the time. It is one model, one agent and small projects that we wrote.

## Ornith 9B on Colab

Started on 1 January 2027 before the Mac had finished, because the free computer was idle. The same eight lists and the same program, `--use ornith --round 2`, 900 seconds for each ticket, the same three conditions, and the same contexts as in the second round. No session had started when we changed the context, because Colab had no free card. Colab can end a session early, so the lists run in parts of four. A list counts if both ways finished it.

## Why "done" was often wrong, and what we changed

In the two rounds above the program said "done" for 72 tickets, and 41 of them were solved. So we ran the first eight lists (40 tickets, only for development) and kept the code. Three mistakes came back: the model removed a function that no test used, it skipped one sentence of the ticket, or it made the same mistake in the code and in its test.

Version `3fc4c29` changes this:

- The program compares the names of functions and classes before and after. If one is gone and the ticket does not speak of it, the agent has to put it back.
- When the tests pass, a fresh session reads the ticket one sentence at a time and tries each with an example. If that breaks something, the files go back to the state before this check.
- Numbered tickets run in their order.
- It starts by itself. Forkwing adds one small project file for Pi and for OpenCode. If the model runs on this computer and the request has several tasks, the file adds the command to the request. With only a sentence in the instructions, Qwen3 4B ignored it and solved 0 of 3.

On the development lists 19 of 40 tickets became 23, and 63 minutes became 103. [Sessions](step-by-step-development-2.jsonl)

## Third round: normal request, two agents. Rules fixed before its first session

- The eight lists of the second set, Qwen3 4B on the Mac, 32,768 tokens of context, 420 seconds for each ticket.
- Pi 1.11.0 and OpenCode 2.7.0, each alone and with `3fc4c29` installed by our installer. Both ways get the same normal request. It does not name Forkwing.
- For each agent, Forkwing has to solve at least six tickets more, break old behaviour in no more lists and leave failing tests in no more lists. If it does not start by itself, that counts against it.
- We show the time, but other tests run on the Mac too, so it decides nothing.

`python3.11 -m bench.local_lists --scripts FORKWING/skills/forkwing/scripts --cases bench/fixtures/small-lists-2 --round 5 --ways alone installed --host pi`

### OpenCode, six of eight lists

*State when we released 1.13.0 on 1 January 2027.* [Twelve sessions](step-by-step-opencode.jsonl)

| Qwen3 4B, 33 tickets | Solved | Lists with old behaviour broken | Lists whose own tests fail | Minutes |
|---|---:|---:|---:|---:|
| OpenCode alone | 2 | 0 of 6 | 4 of 6 | 27 |
| With Forkwing | **22** | **1 of 6** | **0 of 6** | 133 |

It started by itself in all six. It broke old behaviour in list 5, where OpenCode alone changed nothing that our tests noticed. So the rule "in no more lists" is not met. Pi has not run with this version. The round has to be finished before we call it passed or failed.
