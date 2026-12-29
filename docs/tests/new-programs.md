# Think like the user before a new program

In the [second round of the five programs](five-again.md) testers liked the results of Claude Code alone best. They were richer, and all results had faults that show only when somebody uses them in an unexpected way. Forkwing needed less than half the time. So there is room to do more.

**The result:** the first two versions did not pass our rules. The [third one did](#third-try-passed), on twelve new wishes, and is part of Forkwing now.

## The change

For a new program from a wish, the skill now asks the agent to read [one short guide](../../skills/forkwing/references/new-program.md). Before the first line of code it thinks about the person, the real things they bring and what they would miss after a week, and builds at most two of these. When the tests pass, it tries things that clumsy users do.

| What we took from research | Source |
|---|---|
| Writing down what a short wish needs before coding raised the scores on three tests for whole programs: 0.271 to 0.384, 0.451 to 0.543 and 0.012 to 0.273. | [2610.13022](https://arxiv.org/abs/2610.13022) |
| Agents that test web pages find few faults alone, and more with a list from somebody else. So the guide brings the list. | [2603.25226](https://arxiv.org/abs/2603.25226) |

These numbers are from other models and tasks. We found no study that measured if users like extras that they did not ask for.

## The test, rules fixed before the first session

1. Six new wishes, [set 5](../../bench/manifests/practical.json), each with 14 checks. An agent that did not know the change wrote them after the first version of the guide was saved. Later changes to the guide come only from a review by an agent that had not seen the wishes. The one who worked them in had read the wishes.
2. Each wish is built once with the new version, once with Forkwing 1.9.0 and once with Claude Code alone. All three start at the same moment on the same computer. Sonnet 5.6 in Claude Code.
3. A session that ends because of a limit of the account or a fault of our program is repeated once, with its partners. Every other result counts.
4. Two testers judge each wish, as in the [last test](five-again.md): random letters, messages without sentences about tests, a ranking of all three with a favourite or "equal".
5. We keep the change only if all of this is true:
   - **Better than before:** in at least 8 of the 12 rankings the new version stands above 1.9.0.
   - **Not less right:** over both testers it meets at least as many checks as 1.9.0.
   - **Still fast:** its total time and its total price are not higher than those of Claude Code alone, and at most 40% higher than those of 1.9.0.
6. We say that it is better than Claude Code alone on these wishes only if it also stands above it in at least 8 of the 12 rankings and meets at least as many checks.
7. For each session we write down whether the agent read the guide.
8. We publish the result in any case, with time and price beside it.

These rules decide whether we keep a change. They prove little: two equal versions would reach 8 of 12 by chance about one time in five, and the two rankings of one wish are not independent.

## First try: did not pass, by one check

| Six new wishes | With the guide | Forkwing 1.9.0 | Claude Code alone |
|---|---:|---:|---:|
| Favourite, of 12 | **8** | 0 | 4 |
| Average place | **1.4** | 2.8 | 1.8 |
| Checks met of 168 | 165 | **166** | **166** |
| Time | 25:57 | **24:37** | 34:44 |
| Price | $4.31 | **$3.97** | $5.25 |

The version with the guide stood above 1.9.0 in 11 of 12 rankings and above Claude Code alone in 8. It took 5% more time and 9% more money than 1.9.0, and 25% less time and 18% less money than Claude Code alone. The agent read the guide first in all six sessions.

But it met one check less than the others, and our rule asks for at least as many. So this version is not released.

**The check:** in the poll for a date, two people with the same name answer on one phone, and the second replaces the first. One tester saw it, the other did not find it. The program has a link "Answer for another person", but takes the same name on the same phone for a correction. The chart maker has a fault of the same kind that no check covers: whoever opens a kept chart and pastes another table replaces the kept one, with 12 seconds to undo it. Both times a convenience guesses what the person meant and overwrites something.

**Other faults with the guide:** all three chart makers draw a pie although a number is negative, and only say so. The address labels print an entry cut off if it is far too long, though they warn before. The command for contacts keeps one unusual form of a phone number and leaves the example files in the folder without a word, as the one by Claude Code alone does.

**Limits:** AI testers and one session for each side. All three sessions of the address labels lost the network once at the same moment and went on. When we took the sentences about tests out of the messages, an empty first step was left in some of them. The testers saw it and it changed no check.

## Second try, rules fixed before the first session

The guide now says that saved things are replaced only on purpose, that a program keeps both or asks when it cannot tell a correction from something new, and that each extra is tried together with what was there before.

The rules of the first try stay, with these differences:

1. Six new wishes, [set 6](../../bench/manifests/daily.json). Another agent, which knows neither the guide nor the faults above, writes them after this commit. Nearly every program met nearly every check of set 5, so the new checks are meant to be harder.
2. This time neither the guide nor `SKILL.md` changes after the wishes are written.
3. If the two testers disagree about a check of a program, a third tester decides. The third one gets only this check, for all three programs with new random letters, and does not know what the others said. The answer replaces both answers for the program in question: met twice or not at all. What the third one says about the other two programs does not count. We add this because one such case decided the first try. The first result stays as it is.

## Second try: did not pass

| Six harder wishes | With the guide | Forkwing 1.9.0 | Claude Code alone |
|---|---:|---:|---:|
| Favourite, of 12 | **6** | **6** | 0 |
| Average place | **1.75** | **1.75** | 2.5 |
| Checks met of 168 | **162** | **162** | 156 |
| Time | 31:54 | **27:38** | 38:10 |
| Price | $5.446 | **$4.828** | $5.432 |

Two rules were not met. The version with the guide stood above 1.9.0 in 6 of 12 rankings, and 8 were needed. And it was more expensive than Claude Code alone, by 1.4 cents. It stood above Claude Code alone in 9 of 12, as 1.9.0 did. In the first try 1.9.0 had been above Claude Code alone in only 2 of 12, so one set of wishes says little.

**The third tester** decided one check. In the room planner of 1.9.0, nothing is saved any more after "New room" or after a visit to another browser tab, although the page looks as if it worked. One tester saw it, the other did not. The third one saw it again from a clean start.

**Checks that the guide's programs missed:** the loan planner rounds every payment up, so it shows 847.00 where every bank shows 846.99. In the card game a long column hides the numbers of the cards at 1280x800; the agent had looked only at the start of a game. The bed in the room planner is not back in its place after four turns, which all three got wrong. Outside the checks: with a negative amount, saving says that it worked and replaces the good calculation, also with 1.9.0.

**Where the money went:** in one session `look.py` was called 16 times. We read the 123 calls of `look.py` on a server from our last four tests, and in 52 of them the visit had stopped before its end in at least one of the two sizes. Mostly the page had not loaded its data yet, or the agent wanted an entry of a list and `choose` took only files. In several sessions the port was in use, and `look.py` opened the page of another program.

**What we did not do as planned:**

- One session of Claude Code alone, the command that finds words, ended through a fault of our runner. Rule 3 says that its two partners are repeated too, but we repeated only this one. When we noticed it, we knew the totals. Another round could have changed the 1.4 cents, so we left it and count the test as not passed. For this one session the runner had been changed: it now skips files that may not be read.
- The three sessions of one wish run at the same time on one computer. In the room planner the session with the guide typed into the page of the 1.9.0 session, because both had chosen the same port. So test entries of one session went into the running program of the other.
- The wishes say that the program must never touch files outside its own folder. Two of the three commands that find words therefore search only there. We count both ways as right.

## Third try, rules fixed before the first session

Changes since the second try: `look.py` waits up to three seconds for what it looks for, chooses entries of lists, says when both sizes share a server, and stops if the port belongs to a program from another folder. The guide also asks to look at the fullest screen and to round as everybody does.

After two tries, a pass by luck is more likely. So this try is larger and stricter. All rules of the first and second try stay, with the same three ways, start at the same moment, model, two blind testers with random letters, and a ranking of all three. These points replace or add to them:

1. Twelve new wishes, [set 7](../../bench/manifests/home.json) and [set 8](../../bench/manifests/work.json), written after this commit by agents that know neither the guide nor the faults above. Neither the skill nor its scripts change after that.
2. The version with the guide must stand above 1.9.0 in at least 16 of 24 rankings. Two equal versions would reach that about one time in thirteen.
3. It must meet at least as many checks as 1.9.0 over both testers. The third tester decides as in the second try.
4. Its total time and its total price are not higher than those of Claude Code alone, and at most 40% higher than those of 1.9.0.
5. We say that it is better than Claude Code alone on these wishes only if it also stands above it in at least 16 of 24 rankings and meets at least as many checks.
6. If a session ends because of a limit of the account or through a fault of our runner, all three of this wish are repeated together.
7. We decide once, after all twelve wishes, and publish the result in any case.

## Third try: passed

| Twelve new wishes | With the guide | Forkwing 1.9.0 | Claude Code alone |
|---|---:|---:|---:|
| Favourite, of 24 | **17** | 0 | 7 |
| Average place | **1.38** | 2.79 | 1.83 |
| Checks met of 336 | **328** | 324 | 326 |
| Time | 59:11 | **58:14** | 74:36 |
| Price | $9.86 | **$9.66** | $11.53 |

All rules are met, so the guide is part of Forkwing from 1.10.0 on:

- It stood above 1.9.0 in 22 of 24 rankings. 16 were needed.
- It met four checks more than 1.9.0, counted over both testers.
- It took 21% less time and 14% less money than Claude Code alone, and 2% more of both than 1.9.0.
- It stood above Claude Code alone in 17 of 24 rankings and met two checks more. So by rule 5 we say that it was better than Claude Code alone **on these wishes**.

The agent read the guide in all twelve sessions. The host refused 9 of its commands, 12 with 1.9.0 and 56 of Claude Code alone. No session was repeated.

**The lead is in what testers liked, not in the checks.** 328 and 326 of 336 are nearly the same. All three tries together do not say that Forkwing always makes the favourite: in the second one it was level with 1.9.0.

**Where Claude Code alone was better:** both testers liked its draughts and its arithmetic worksheets best. In the worksheets of the guide the print buttons do nothing. The program has a function of its own called `print`, and that replaces the one of the browser. The agent had checked how the printed page looks, but it never pressed the button, and its message asked the teacher to print one sheet first.

**What the programs with the guide missed:** besides the worksheets, a blood pressure of 1420 is cut to 142 and saved without a word, and in the family tree a child can be older than its parent. All three ways made these two faults.

**The third tester** decided seven answers about six programs from five wishes. Four went against 1.9.0 or Claude Code alone, two in favour of 1.9.0 and one against the guide. Without the third tester the guide would have 329, 1.9.0 323 and Claude Code alone 329. The decision would be the same.

**Limits:** AI testers, and one session for each side. The two rankings of one wish are not independent. Two messages of Claude Code alone, for the blood pressure and the music player, kept a sentence that says what was not tested, although we remove such sentences. Some testers were stopped by a limit of the account and went on later from where they were. For checks about another day or a full list they changed the clock or filled in the data through the program's own address. After the test we moved one guide for optional helpers into another file. The sessions had not used it.

The [records](new-programs.jsonl) have one line for each session.
