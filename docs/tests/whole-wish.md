# Does the program do all that the person meant?

In our [last test](keep-typing.md) a change took the faults from 36 to 22, but testers liked the programs a little less. They chose by single decisions about the task: two children of one family booked at the same time without a warning, an answer that the page never shows, a printout whose greys look the same.

The version that we test here has three changes:

- **The change of the last test,** as it was: `look.py` notices typed text that goes away, a first press that is lost and a text that is cut. The guide says that open entries stay.
- **One more look at the wish before the first line of code.** The agent stops being the maker for a moment and advises the person. It looks for places where its plan gives less than they expect, with five examples from the reports of our testers. The idea comes from [a study](https://arxiv.org/abs/2611.16289) in which agents solved more tasks after they had acted as an adviser and named where a requirement could be handled differently.
- **Paper.** `look.py` has a new step `print`. It shows the first and the last page as a printer gives them, in black and white and without the backgrounds that browsers leave out, and says how many pages there are.

We test all of this together, so the result will say nothing about one part alone.

## Rules, fixed before the wishes were written

1. Twelve new wishes with 14 checks each, sets 13 and 14, for programs in which people enter and change their own things. Two agents that do not know this change write them after this commit. A reviewer who does not know the wishes may still find faults in the three changes. We repair these before the first session. After the first session nothing changes.
2. Each wish is built once with the new version and once with Forkwing 1.10.1, at the same moment on the same computer. Sonnet 5.6 in Claude Code.
3. A session that ends because of a limit of the account or a fault of our program is repeated once, with its partner. Every other result counts.
4. Readers who do not know the change use every control of both programs ([instructions](../../bench/manifests/hunter.md)). Others try each reported fault again ([instructions](../../bench/manifests/again.md)). Only confirmed faults count.
5. A confirmed fault is **about typing** if text or a choice that was not saved yet went away because of a press on something else, if the first press after typing reached nothing, or if a text was cut without a word. Somebody who does not know which version made which program decides that for each fault.
6. Two testers judge each wish as in [earlier tests](new-programs.md), with a favourite or "equal". If they disagree about a check, a third tester decides it and gets nothing but this check. The answer replaces both.
7. We keep the change only if all of this is true. The limits are the same as last time:
   - **It does its job:** at most half as many faults about typing as 1.10.1, and at least four fewer.
   - **Nothing else gets worse:** not more confirmed faults in total.
   - **Still fast:** total time and total price are at most 15% higher.
   - **Not less right, not less liked:** it meets at least as many checks and is the favourite at least as often.
8. We publish the result in any case, and all four points, also if one of them fails early.

Twelve pairs can show a large difference only. All judges are AI.
