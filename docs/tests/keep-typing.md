# Does typed text stay?

In our [last test](every-button.md) one mistake made up a third of all faults in 24 new programs: somebody types something, presses another button before saving, and what they typed is gone. A picture does not show it. Two smaller faults have the same origin, a page that is drawn again: the first press after typing reaches nothing, and a long text is cut without a word.

We tried a version with two changes:

- `look.py` looks at the fields that it filled, just before and after it presses a button that belongs to something else. It says when an entry went away, when the first press after typing was lost, and when a field takes only a part of the text. It needs no extra visit and no new command.
- The guide for new programs got two sentences: open entries stay when the page is drawn again or another button is pressed, unless that button is there to discard them, and a text that is too long gets a reason and is not cut.

**The result:** it did what it was made for. The faults about typing went from 17 to 7 and all faults from 36 to 22, at nearly the same time and price. But testers who did not know the versions chose the programs of Forkwing 1.10.1 as their favourite 13 times and the new ones 11 times. Our rules ask for at least as many, so Forkwing does not have the change yet.

## Result

| Twelve new wishes, each built twice | With the change | Forkwing 1.10.1 | Our rule |
|---|---:|---:|---|
| Faults about typing | **7** | 17 | met: at most 8, and at least four fewer |
| All confirmed faults | **22** | 36 | met: not more |
| Time of all twelve | 69:26 | **69:04** | met: 0.5% more, 15% allowed |
| Price of all twelve | $10.84 | **$10.30** | met: 5.2% more, 15% allowed |
| Checks met, two testers, of 336 | 321 | **322** | not met: one fewer |
| Favourite, of 24 | 11 | **13** | not met: two fewer |

[All rows, with every fault and every answer of the testers](keep-typing.jsonl)

The new version had fewer faults in 7 wishes, as many in 4 and more in one, the till of a stall. All programs together have 1,244 controls, 622 for each version.

## What we learned

**Fewer faults did not make a favourite.** The testers hardly ever named lost text as their reason. They chose by single decisions about the task. These went against the new programs:

- A school books two children of one family with two teachers at the same time, and nobody is warned.
- Actors tap "I cannot come", and the page never shows what they chose.
- The change to give back disappears a few seconds after a sale.
- A holiday calendar for the wall shows days away, public holidays and weekends in nearly the same grey when it is printed in black and white.
- A shop can give a thing back to its owner only after 90 days.
- A wrong meter reading, ten times the usual use in one day, is saved without a question.
- Two phones of the same family answer for a football game, and the second one undoes the first without a word. This is a lost entry too, but one that was already saved, so our change does not look for it.

Neither of our two changes is about such points. They may be chance, or the longer guide may draw attention away from them. Twelve pairs cannot tell these two apart. If both versions were equally good, the last two points of our rules would still fail often. We knew the rules before, so they count.

**Next:** the same change again with a repair for the points above, on new wishes. [It passed](whole-wish.md).

The account reached its limit while the two pages for lifts to football games were built. By rule 3 we built this pair once more.

**Limits:** one model, one way of working, one build of each wish with each version, all judges are AI. The change itself is in the history of this repository, commit `c244e0e`.

## How the faults were counted

Twelve readers used every control and reported 61 faults. Six others tried each one again from an empty start, with their own scripts, and decided which ones are about typing. 58 were confirmed, two had the same cause as another one in the same program, and one did not happen with a real double press. None of them knew the versions. A fault is about typing as rule 5 says it. If only entries count that went away because of another press, it is 6 against 13. We compared all programs with the originals afterwards: nothing had changed.

The two testers disagreed about nine answers. Rule 6 says "as in earlier tests", and there a third tester decided such cases. We left the third one out, which departs from our rules. The checks, 321 against 322, could have turned either way. The favourites could not, and they alone are enough for the decision.

## Rules, fixed before the wishes were written

1. Twelve new wishes with 14 checks each, sets 11 and 12, for programs in which people enter and change their own things. Two agents that do not know this change write them after this commit. The version does not change after that, with one exception: while the wishes were written, a reviewer who did not know them found false alarms of the new notes. We repaired these before the first session. After the first session nothing changes.
2. Each wish is built once with the new version and once with Forkwing 1.10.1, at the same moment on the same computer. Sonnet 5.6 in Claude Code.
3. A session that ends because of a limit of the account or a fault of our program is repeated once, with its partner. Every other result counts.
4. Readers who do not know the change use every control of both programs ([instructions](../../bench/manifests/hunter.md), the same as last time). Others try each reported fault again ([instructions](../../bench/manifests/again.md)). Only confirmed faults count.
5. A confirmed fault is **about typing** if text or a choice that was not saved yet went away because of a press on something else, if the first press after typing reached nothing, or if a text was cut without a word. Somebody who does not know which version made which program decides that for each fault.
6. We keep the change only if all of this is true:
   - **It does its job:** at most half as many faults about typing as 1.10.1, and at least four fewer.
   - **Nothing else gets worse:** not more confirmed faults in total.
   - **Still fast:** total time and total price are at most 15% higher.
   - **Not less liked, not less right:** if the three points above are met, two testers judge each wish as in [earlier tests](new-programs.md). The new version meets at least as many checks and is the favourite at least as often.
7. We publish the result in any case.

Twelve pairs can show a large difference only. All judges are AI.
