# Does it help a small model when we find the file?

A small model often gets a request that names no file, such as "The settings page says Pasword". The local relay now searches the project for the rare words of the request. If one file clearly fits, the model sees the lines around the match. If several fit equally well, it sees up to three names.

## Rules, fixed before the counted sessions

One Mac (M2 Pro, 16 GB) runs Qwen3 4B (Q4_K_M) with llama.cpp b13747 and one slot. Pi 1.11.0 and OpenCode 2.7.0 each do the eight development tasks of the [relay test](local-relay.md) in three ways: alone, with the relay of `679724b` (the same as in 1.12.1) and with the relay of `3204c06`, which only adds the search. These are 48 sessions of at most 420 seconds. The three ways of a task follow each other on the same server, with the same seed and a cleared slot, and the order rotates.

The search stays if both are true:

1. The relay with the search solves at least as many tasks as the relay without it, and at least one more in the tasks that name no file.
2. It breaks no more projects.

We know these tasks, so the result only decides whether we keep working on the search. It is not proof that Forkwing is better. That needs new tasks. Seconds and tokens are shown but decide nothing, because other tests run on the Mac at the same time. The guard stops our model if less than 2% of memory is free. A stopped group of three is repeated once.

Before these rules, six sessions of the task "spelling" checked that the program works: alone 1 of 2, old relay 0 of 2, new relay 1 of 2. They used other relay versions and do not count.

Run it with [bench/one_machine.py](../../bench/one_machine.py).

## Second round on another computer

Added on 31 December 2026, when three sessions on the Mac were finished and before the first session of this round. A free Colab T4 repeats all 48 sessions with other seeds (`--round 2`). The two rules above then count both rounds together. We show both rounds on their own too. The program is [bench/colab_round.py](../../bench/colab_round.py).

## Result

Both rounds are complete, 96 sessions without an interruption. [All sessions](find-the-file.jsonl)

| | Solved, Mac | Solved, Colab | Solved, both | Projects broken | Changed nothing |
|---|---:|---:|---:|---:|---:|
| Agent alone | 1 of 16 | 0 of 16 | 1 of 32 | 5 of 32 | 17 of 32 |
| Relay of 1.12.1 | 2 of 16 | 1 of 16 | 3 of 32 | 11 of 32 | 8 of 32 |
| Relay with the search | 3 of 16 | 1 of 16 | 4 of 32 | 11 of 32 | 3 of 32 |

The search passes both rules: 4 solved instead of 3, one more in a task that names no file (the queue), and as many broken projects as without it. One task more is weak evidence, so we claim nothing from it.

**The important result is a bad one.** With either relay Qwen3 4B broke 11 of 32 projects, and only 5 when it worked alone. Alone it often changed nothing, so it had less chance to break something. In 20 of the 22 broken sessions with a relay it had run a test command. In 19 of the 22 the relay had reminded it once to repair what fails. It tried, failed again and ended anyway. The relay reminds only once, and that is what we change next.

This model solved almost none of these tasks in any way. It is too small for them.

## The same question with a stronger model

Rules fixed on 1 January 2027, before the first session. Qwen3 4B is too weak to show much here. Ornith 9B (Q4_K_M) solved about half of these tasks in an [earlier test](local-relay.md#ornith-at-900-seconds), so it can show more.

- A free Colab T4 runs the same 48 sessions with `--use ornith --round 5`. A session may take 900 seconds, as in the earlier test.
- The search stays if the relay with it (`3204c06`) solves at least as many tasks as the relay of 1.12.1 (`679724b`) and breaks at most one project more. Otherwise we take it back, also for smaller models.
- Colab can end a free session early. Then only complete groups of three count, and we say how many there were. With fewer than twelve groups we decide nothing.
- We know these tasks, so the result says nothing about new ones.

**Result: not enough sessions to decide.** Colab ended the session after 35 of 48, so 11 groups are complete and we had asked for twelve. [Sessions](find-the-file-ornith.jsonl)

| Ornith 9B, 11 complete groups | Solved | Projects broken | Minutes |
|---|---:|---:|---:|
| Agent alone | 7 | 1 | 39 |
| Relay of 1.12.1 | 7 | 1 | 37 |
| Relay with the search | 8 | 1 | 24 |

It points the same way as with Qwen3 4B, one task more, but that is still a weak sign.
