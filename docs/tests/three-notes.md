# Do up to three notes prevent broken projects?

In the [last test](find-the-file.md) Qwen3 4B broke 11 of 32 projects with the relay and 5 without it. In 19 of the 22 broken sessions the relay had reminded it once that files had changed and a test was missing or failed. The model tried again, failed and ended anyway.

The relay of `ee4655f` can remind it up to three times, but only if the test is still missing or failing and the model has changed or tested something since the last note. The third note asks it to undo its own changes if it cannot repair them.

## Rules, fixed before the first session

The same eight tasks, two agents, model and limits as in the last test, with new seeds: round 3 on the Mac and round 4 on a free Colab T4. Three ways: alone, the relay with the search (`3204c06`, one note) and the same relay with up to three notes. That makes 96 sessions.

The change stays if all of this is true for both rounds together:

1. It breaks at least three projects fewer than the relay with one note.
2. It solves at most one task fewer.
3. It takes at most 1.5 times as long in total.

We know these tasks. The result decides about the change and proves nothing about new tasks. We publish it whatever comes out.
