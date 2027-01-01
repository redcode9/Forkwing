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

## Ornith 9B on Colab

Started on 1 January 2027 before the Mac had finished, because the free computer was idle. The same eight lists and the same program, `--use ornith --round 2`, 900 seconds for each ticket, the same three conditions. Colab can end a session early, so the lists run in parts of four. A list counts if both ways finished it.
