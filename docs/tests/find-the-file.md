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

