# Does typed text stay?

In our [last test](every-button.md) one mistake made up a third of all faults in 24 new programs: somebody types something, presses another button before saving, and what they typed is gone. A picture does not show it. Two smaller faults have the same origin, a page that is drawn again: the first press after typing reaches nothing, and a long text is cut without a word.

The version that we test here has two changes:

- `look.py` looks at the fields that it filled, just before and after it presses a button that belongs to something else. It says when an entry went away, when the first press after typing was lost, and when a field takes only a part of the text. It needs no extra visit and no new command.
- The guide for new programs got two sentences: open entries stay when the page is drawn again or another button is pressed, unless that button is there to discard them, and a text that is too long gets a reason and is not cut.

## Rules, fixed before the wishes were written

1. Twelve new wishes with 14 checks each, sets 11 and 12, for programs in which people enter and change their own things. Two agents that do not know this change write them after this commit. The version does not change after that, with one exception: while the wishes were written, a reviewer who did not know them found false alarms of the new notes. We repaired these before the first session. After the first session nothing changes.
2. Each wish is built once with the new version and once with Forkwing 1.10.1, at the same moment on the same computer. Sonnet 5.6 in Claude Code.
3. A session that ends because of a limit of the account or a fault of our program is repeated once, with its partner. Every other result counts.
4. Readers who do not know the change use every control of both programs ([instructions](../bench/manifests/hunter.md), the same as last time). Others try each reported fault again ([instructions](../bench/manifests/again.md)). Only confirmed faults count.
5. A confirmed fault is **about typing** if text or a choice that was not saved yet went away because of a press on something else, if the first press after typing reached nothing, or if a text was cut without a word. Somebody who does not know which version made which program decides that for each fault.
6. We keep the change only if all of this is true:
   - **It does its job:** at most half as many faults about typing as 1.10.1, and at least four fewer.
   - **Nothing else gets worse:** not more confirmed faults in total.
   - **Still fast:** total time and total price are at most 15% higher.
   - **Not less liked, not less right:** if the three points above are met, two testers judge each wish as in [earlier tests](new-programs.md). The new version meets at least as many checks and is the favourite at least as often.
7. We publish the result in any case.

Twelve pairs can show a large difference only. All judges are AI.
