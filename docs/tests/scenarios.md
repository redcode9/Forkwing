# The same tests for every version

Does a new version of Forkwing really give better results? Only the same test can show it. So these scenarios stay as they are, and we repeat them.

| Scenarios | What people ask for | Checks each |
|---|---|---:|
| [Set 1](../../bench/manifests/showcase.json) | a game, a program for a shop, a tool that cleans a Mac, a restaurant website, an app for money | 16 |
| [Set 2](../../bench/manifests/look.json) | a seating plan, a workout timer, a recipe box, a quiz show, a photo show, a painting studio for children | 12 |
| [Set 3](../../bench/manifests/programs.json) | a booking page with logins and a database, a command that tidies files, a report from messy data, an interface for other programs, an app without internet, a program that watches pages | 12 |
| [Set 4](../../bench/manifests/everyday.json) | shared costs of a trip, a flash card trainer, a CV maker, a backup command, and two small programs that exist already and shall do more: a family to-do list and a birthday reminder | 12 |
| [Set 5](../../bench/manifests/practical.json) | a sudoku game, address labels, making photos smaller, a chart maker, a poll for a date, a command that joins double contacts | 14 |
| [Set 6](../../bench/manifests/daily.json) | a card game, the table of a table tennis club, a loan planner, a habit tracker, a room planner, a command that finds words in files. Harder checks | 14 |
| [Set 7](../../bench/manifests/home.json) | draughts, household jobs in turns, a blood pressure diary, a family tree, a music player, a list of the freezer. Harder checks | 14 |
| [Set 8](../../bench/manifests/work.json) | orders in a café, a gradebook, worksheets with sums, a time tracker, a shift planner, a command that writes letters from a list. Harder checks | 14 |
| [Set 9](../../bench/manifests/leisure.json) | drawing names for presents, jigsaws from own photos, a typing course, pocket money, word searches, the books at home. Harder checks | 14 |
| [Set 10](../../bench/manifests/office.json) | members and fees of a club, repair jobs, dates that must not be missed, lesson cards, a plan for a renovation, a secret vote. Harder checks | 14 |
| [Set 11](../../bench/manifests/family.json) | meter readings at home, a vegetable garden, knitting patterns, lifts to football games, packing for camping, rehearsals of a theatre group. Harder checks | 14 |
| [Set 12](../../bench/manifests/trade.json) | cutting boards with little waste, how much people in a care home drink, booking talks with teachers, the till of a stall, holidays in an office, selling things for others. Harder checks | 14 |
| [Set 13](../../bench/manifests/clubs.json) | nest boxes in a park, neighbours who cook for a family, formations of a dance group, sharing out a grandmother's things, a diary for bee hives, a diary that shows the same day in earlier years. Harder checks | 14 |
| [Set 14](../../bench/manifests/services.json) | rooms for holiday guests, allergens in a bakery, reports of damage in a village, a wound diary for a nurse, exercise plans of a physiotherapist, stand-ins for sick teachers. Harder checks | 14 |

## Rules

1. **A scenario never changes after its first session.** That covers the request, the checks, the model and the limits. A [test](../../tests/unit/test_showcase.py) holds their fingerprints and fails when a word changes. A scenario with a mistake stays, and a corrected one gets a new name.
2. **The test of the results stays the same too.** Testers get [these instructions](../../bench/manifests/tester.md) and do not know who made what.
3. **Two versions are compared under the same conditions.** Saved results of an older version count only with the same model and the same version of Claude Code. Otherwise the older version runs again, at the same time as the new one.
4. **Old scenarios show progress, new ones show that it is real.** We learn from the faults in these results, so Forkwing could become good at just these. Each round therefore adds new kinds of scenarios, written by somebody who does not know the change.
5. **Every round is published,** with checks, time and price, also when the new version is not better. One session per scenario is an example. We repeat sessions before we claim an effect.

Results: [set 1](showcase.md), [sets 2 to 4](look.md). We worked out the expected numbers of the report in set 3 by hand before we fixed it.

Next kind to add: a move to a new version of a library.

The first testers of set 1 worked with longer instructions written for the game and the shop. From set 2 on everybody gets the fixed text.
