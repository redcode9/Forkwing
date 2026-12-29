# Does every button work?

In saved results of our [earlier tests](new-programs.md) we found buttons that did nothing. The agent had opened the page and looked at it, but had never pressed them. So we tried a version in which `look.py` names the buttons that no visit has pressed, says when a field cuts off what was typed, and can tap twice quickly. The guide for new programs asked the agent to press each kind of button once, and to stop combinations that make no sense instead of cutting or changing an entry without a word. The text of the skill was a little shorter, and the agent had to say in its report what it changed after the last look. We tested all of this together, so the result says nothing about one part alone.

**The result:** it did not help, so Forkwing does not have it. Twelve new programs built with it had 31 faults, the same twelve built with Forkwing 1.10.1 had 27, and they took 17% more time.

## Result

| Twelve new wishes, each built twice | With the change | Forkwing 1.10.1 | Our rule |
|---|---:|---:|---|
| Confirmed faults | 31 | **27** | not met |
| Fewer faults than the other | in 4 wishes | **in 5 wishes** | not met |
| Time of all twelve | 71:33 | **61:11** | not met: 16.9% more, 15% allowed |
| Price of all twelve | $10.43 | **$9.78** | met: 6.6% more |

[All rows, with every fault](every-button.jsonl)

We left out the testers of rule 4. Time and faults had already decided, and no judgement could have changed that. So we do not know which programs people would like more.

The agent did press more buttons: it opened its programs 65 times instead of 54, with twice as many steps. The faults that remained mostly need two things at once, such as an open entry and a press somewhere else. A list of single buttons does not lead there.

## What we learned

**One mistake made up a third of all faults, in both versions.** Somebody types something, presses another button before saving, and what they typed is gone: 19 of 58. Pressing "In work" on a repair job empties the spare part that was just being entered. The page is drawn again after each press, and nobody kept the open entries.

Two smaller groups:

- **Cut without a word:** 6 times a long text was shortened, to between 100 and 3,000 characters, and nobody said so.
- **The first press does nothing:** in both plans for a renovation. The entry is saved when the mouse goes down on a button. The page then draws the button again before the mouse goes up, so the press reaches nothing.

A program can see these faults, a picture cannot. That is the next thing we try.

The account reached its limit while the two word searches were built. By rule 3 we built this pair once more.

**Limits:** one model, one way of working, one build of each wish with each version, all judges are AI. 31 and 27 are too close to say that the change made programs worse.

## How the faults were counted

Twelve readers used 1,008 controls and reported 63 faults. Four others tried each one again from an empty start, with their own scripts, and did not know which version made which program. All 63 were real, but 5 had the same cause as another one in the same program and do not count twice. One was seen only with an event sent by a script. Without it the result is 30 to 27.

Two of the four copied files into the folders of the others by mistake and removed them again. We compared all 24 programs with the originals afterwards: nothing had changed.

## Rules, fixed before the wishes were written

1. Twelve new wishes with 14 checks each, sets 9 and 10. Two agents that do not know this change write them after this commit. The skill does not change after that.
2. Each wish is built once with the new version and once with Forkwing 1.10.1, at the same moment on the same computer. Sonnet 5.6 in Claude Code.
3. A session that ends because of a limit of the account or a fault of our program is repeated once, with its partner. Every other result counts.
4. Two testers judge each wish as in the last test: random letters, messages without sentences about tests, the 14 checks, and a favourite or "equal". If they disagree about a check, a third tester decides.
5. A third reader who knows neither the change nor the checks uses every button, link and field of both programs once and lists what does nothing, does the wrong thing or loses what was typed ([instructions](../../bench/manifests/hunter.md), written after the first two pairs were built and before anybody judged a program). We try each reported fault again ourselves before we count it ([instructions](../../bench/manifests/again.md)).
6. We keep the change only if all of this is true:
   - **Fewer faults:** the new version has fewer confirmed faults of rule 5 over all twelve wishes, and fewer in more wishes than it has more.
   - **Not less right:** it meets at least as many checks.
   - **Not less liked:** it is the favourite at least as often as 1.10.1 is.
   - **Still fast:** its total time and its total price are at most 15% higher.
7. We publish the result in any case.

Claude Code alone is not part of this round, so it says nothing about other ways of working. Twelve pairs can show a large difference only.
