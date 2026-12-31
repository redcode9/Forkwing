# What does the optional model comparison do?

The low-cost guide starts every worker on the small model. It does not call
`check.py --pick`. This optional command still lets you compare models using
the formula from our [earlier runs](public-check.md#rerun-with-the-corrected-formula).

## What it looks at

For each model it takes the expected price times the expected time of a task, including the part that the strong model has to do again:

- **Price and time of a model** next to the strongest one: Haiku 0.06 and 0.3, Sonnet 0.4 and 0.5. They come from our recorded [low-cost](small-first.md) and [ticket](backlog-check.md) tests. For a model that we do not know, each step down counts as half.
- **Reading and checking** by the strong model: 0.13 of its price and 0.5 of its time for a task.
- **How often a task fails** at the first complete check. `check.py --all --model haiku` counts this in your project. Before there are results it assumes that four of five pass.

The lowest product wins. If something fails, the full price and time of the strong model are added. If your strong model is Sonnet, reading, checking and repairing count at the price and time of Sonnet.

## When the choice changes

With Opus as the strong model, computed with the program itself, without a model:

| Haiku passed at the first check | Start with |
|---|---|
| No result yet | Haiku |
| 17 of 20 | Haiku |
| 10 of 20 | Haiku |
| 5 of 20 | Opus |
| 2 of 8 | Haiku |
| 1 of 8 | Opus |
| 0 of 4 | Opus |

So a few bad tasks do not change it, and a model that fails most of the time is dropped after four. With Sonnet as the strong model there is less to save, so the choice leaves Haiku earlier, for example at 10 of 20 or after three failed tasks.

## Does the formula fit real sessions?

In our recorded test Haiku alone solved 17 of 20 tickets. With this number the formula expects 0.35 of the price and 0.96 of the time of Opus. The sessions in which Haiku started and Opus repaired cost $4.88 instead of $14.77 and took 48 minutes instead of 51. That is 0.33 and 0.94, with 20 instead of 19 tickets solved.

**This is no independent proof.** The cost of reading and checking comes from the same sessions, so the formula had to come close. It was one project, ten tickets done twice.

With Sonnet as the strong model our first formula was wrong and never chose Haiku. The [test with public tickets](public-check.md) found that. With the correction twenty tickets cost $1.77 instead of the $5.52 of Sonnet alone, with 19 solved in both. We have not yet measured a project in which the small model is weak and the choice moves away from it.

## Limits

- Only the first check of a task counts. A repair says nothing about the model that started. If a round is given up without a commit, its next check is not counted either.
- It knows prices of 2026 and three model families. Change `KNOWN` in `check.py` if yours differ.
- It never starts a model. Your agent does that, and only with models that your host offers.
