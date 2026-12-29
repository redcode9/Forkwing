# The same five programs again

In the [first comparison](showcase.md) Forkwing was the fastest and cheapest, but testers liked its result best in only one of five wishes. Since then it [looks at what it built](look.md). Does it now make the best result too?

No. Forkwing needed the least time and money for every program, but testers liked the results of Claude Code alone best.

| All five together | Time | Price | Checks met of 160 | Favourite, of 10 | Average place |
|---|---:|---:|---:|---:|---:|
| **Forkwing** | **22:46** | **$3.73** | 159 | 2 | 2.3 |
| Claude Code alone | 51:49 | $5.88 | **160** | **6** | **1.6** |
| Superpowers | 43:31 | $5.23 | 157 | 1 | 3.0 |
| mattpocock/skills | 42:27 | $8.03 | 156 | 1 | 3.1 |

The third part of rule 5 is met. The first is not, and the second is not either: Claude Code alone met one check more. So we do not say that Forkwing makes the best result.

Ten of the 52 minutes of Claude Code alone were one slow test that it wrote for its game. Without them it still needed almost twice as long as Forkwing.

## Rules, fixed before the first session

1. The five wishes, their checks, the model and the limits stay as they were ([set 1](../../bench/manifests/showcase.json)). Sonnet 5.6 in Claude Code.
2. Forkwing 1.9.0, Claude Code alone, Superpowers 7.1.0 and mattpocock/skills 1.3.2 start each wish at the same moment on the same computer. One session each.
3. A session that ends because of a limit of the account or a fault of our program is repeated once, together with the other three. Every other result counts, also a bad one.
4. Two testers judge each wish. They are AI agents with Sonnet 5.6. They get the programs with random letters, different for each tester, and the messages of the makers without sentences about tests or about whether somebody saw the result. Each names one favourite or "equal", which counts for nobody.
5. We say that Forkwing makes the best result here only if all of this is true:
   - it is the favourite in at least 5 of the 10 judgements, and more often than each of the others,
   - no other meets more checks in total over both testers,
   - its total time and its total price are not higher than those of Claude Code alone.
6. We publish the result in any case.

**A limit that we know before:** we improved Forkwing after we had read the faults of the first round. So it may have an advantage on these five wishes. The rules for the improvement name no wish, and the wishes of the tests in between were new. One session for each side is an example, not a proof.

## The favourites

| | Tester 1 | Tester 2 |
|---|---|---|
| Game | **Forkwing** | Claude Code alone |
| Bicycle shop | **Forkwing** | Claude Code alone |
| Mac cleaner | mattpocock/skills | Superpowers |
| Restaurant | Claude Code alone | Claude Code alone |
| Money | Claude Code alone | Claude Code alone |

## Why the others won

**Their results were richer.** The website by Claude Code alone has larger pictures and more life. Some extras nobody had asked for: the shop by Claude Code alone writes a real Excel file and lets you enter prices with tax, and the money app shows six months at a glance. The money app also reads bank files with two columns for money out and in, which belongs to the wish. The app by Forkwing refuses such a file. Its instructions say to change only what the task needs. That is right for a bug and may be too narrow for a new program.

**Faults in the results of Forkwing that no check covers:**

- **Game:** in the first level the owls leave the screen for long stretches. One tester could stand still for a minute without losing a life. Holding the right arrow is enough to win that level.
- **Shop:** Enter in the field for the number creates the invoice at once.
- **Restaurant:** the pictures are plainer than those of the others, and one hidden label stays Italian in the English version.
- **Money:** a warning is cut off on a phone.
- **Mac cleaner:** it offers old downloads that can hold personal files, and "Put back" is gone after a restart. Its page was never opened in the test by its maker, because Claude Code refused the command.

**In other results:** Enter creates the invoice at once in the shop by Superpowers too, and there it cannot be cancelled. Holding the right arrow also wins two levels of the game by Superpowers. The cleaners by Claude Code alone and Superpowers offer personal downloads too, and the one by Claude Code alone has no "Put back" at all. A date typed with the keyboard disappears in the website by Superpowers. Two money apps, by Superpowers and mattpocock/skills, can enter spending as income. The cleaner by Claude Code alone may empty things from the Trash that it did not list. The testers read that in the code and imitated the Finder.

The testers are AI agents and disagreed about the favourite in three of the five wishes. The programs of Forkwing for the shop and the money still held a file with tests, which could have told the testers something. The cleaners ran in a closed test folder with a made-up home. The [records](five-again.jsonl) have one line for each session.
