# One session, ten tickets

One agent solved every [single task](real-bugs.md#third-set-swe-bench-pro) we took from SWE-bench Pro. This check gives it ten of them at once. It may forget a ticket, run out of attention or take long. Splitting the work could help here.

The 20 Ansible tasks form two random groups of ten. Each ticket has its own copy of Ansible at the right revision, so the tickets are independent. This setup is artificial. The descriptions and hidden tests are real.

## Rules, fixed before any run

1. Haiku 5.5 in Claude Code works on both groups alone, with Forkwing called by name and with Superpowers 7.1.0. That is six runs in one shuffled order. The request is the same. It does not mention agents or parallel work, and it says that nobody can answer questions.
2. A ticket counts only if all its published tests pass. The limit is 90 minutes and $12 per run.
3. We follow up with new groups and Sonnet 5.6 only if Forkwing solves at least three of the 20 tickets more than the agent alone, or solves no fewer than one less in at least 25% less time.
4. Otherwise we publish the result and look for the cause.
5. Six runs cannot prove an advantage. We report all of them and change no score.
