# Two tickets, one file, a clean merge and a broken result

A reader of our [post on Reddit](https://www.reddit.com/r/ClaudeCode/comments/1yy5mu6/20_real_tickets_solved_for_208_instead_of_552/) proposed this test. Two tickets change different functions of one file. Git can merge both changes without a conflict. Does the program still work?

Our [public tickets](public-check.md) could not answer that, because each ticket had its own copy of the project.

**Yes, it breaks.** We ran it on 31 December 2026. With one agent per ticket and a plain merge by Git, only 3 of 8 lists ended right. In four lists Git reported no conflict in the program, and the program was still wrong. With Forkwing all 8 were right. Claude Code alone and Ultracode also got all 8 right, so this is no reason to choose Forkwing over them.

| Way | Right | This fault | Conflict in the program | Price |
|---|---:|---:|---:|---:|
| One agent per ticket, then a merge by Git | 3 of 8 | 3 | 1 | $2.55 |
| Claude Code alone | 8 of 8 | 0 | 0 | $1.12 |
| Forkwing | 8 of 8 | 0 | 0 | $2.49 |
| Ultracode | 8 of 8 | 0 | 0 | $2.89 |

- **The fourth broken list.** In case 6 the merge also failed the hidden test of ticket 2, for the same reason: one ticket changed weights to `Decimal`, the other one still handled them as `float`. By our rules it does not count as this fault, but it is the same mistake.
- **The tests noticed it, if somebody runs them.** In all four broken lists the tests that the agents had written failed on the merged project. Each agent had seen only its own tests pass.
- **Forkwing was expensive here.** These lists are small. It still started three agents in 6 of 8 lists, and cost 2.2 times as much as Claude Code alone for the same result. It gave tickets 1 and 2 to the same agent each time, or did everything itself. For four small tickets it should not start agents at all. We will change that and test it with new lists.
- **The final check alone is not enough.** On the eight prepared merges `check.py` named two as a new failure and called two unknown. It passed four, because no existing test covered both changes together.
- **Conflicts in tests.** In cases 3, 6 and 7 Git found a conflict in a test file and we kept both sides. In cases 3 and 7 one of the project's tests fails afterwards, although the program is right.

No session ended early and none was repeated. We ran each list once per way. [Every session](same-file.jsonl) · [All cases](../../bench/fixtures/same-file) · [Program](../../bench/same_file.py)

## Rules, fixed before the cases were written

1. **Cases.** Eight small Python projects with their own tests. Each has four tickets. Tickets 1 and 2 change different functions of the same file, and together they need care: one changes what a function returns or expects, the other one uses it. Tickets 3 and 4 are independent and in other files. The text of the tickets never says that two of them are linked. An agent that did not see our instructions writes the cases, and another one checks that every demand can be read in the tickets or the code.
2. **Every case must prove itself without a model.** Each ticket's hidden test fails at the start. The change for ticket 1 and the change for ticket 2 each pass their own hidden test alone. Git merges them without a conflict. The hidden test of both together fails on that merge and passes on the reference. A case that cannot show this is repaired before the first session or dropped, and we say so.
3. **Four ways of working**, once per case, Sonnet 5.6 in Claude Code:
   - *Split and merge:* four sessions, one per ticket, each in its own copy. Git merges the four results in the order of the tickets. Nobody looks at the result afterwards.
   - *Claude Code alone:* one session gets the whole list.
   - *Forkwing:* the same list and the same words after `/forkwing`.
   - *Ultracode:* the same list with the setting `ultracode` of Claude Code. We added this way after the cases were written and before the first session. It may cost $10 and take an hour per case, the others $3 and half an hour.
4. **What counts.** A case is right if the hidden tests of all four tickets and the hidden test of both together pass, and the old tests of the project that the reference keeps still pass. For split and merge we also count conflicts, and whether the tests in the merged project notice the fault. The fault of this test is one thing only: tickets 1 and 2 each pass their own hidden test in the result, and the test of both together fails. We count it apart from every other mistake. If Git finds a conflict in test files only, we keep the lines of both sides. A conflict in the program itself is a visible stop, so we count it as a conflict and neither as right nor as the fault.
5. **What we may say.** "Forkwing avoids this fault" needs at least 7 of 8 right and at least three more than split and merge. "Better than Claude Code alone" and "better than Ultracode" each need at least three more right than that way. Otherwise we say that there is no clear difference.
6. **The final check, without a model.** We put the two changes together as Git merges them, with the tests that belong to each ticket, and run `check.py` as the lead does. We report how many of the eight broken results it names as a new failure, how many it calls unknown and how many it passes. There is no threshold.
7. A session that ends because of a limit of the account or a fault of our program is repeated once. Every other result counts.
8. We publish every session and all cases, whatever comes out. We expect about $10, and more for Ultracode.

Eight small cases that somebody wrote for this fault say nothing about how often it happens in real projects.

The eight cases were finished, checked by a second agent and closed before the first session. Checksum of all their files: `f6983efd0cc7bafa0d10d365d156be67e49538aa555e74184d7eab0d36a22f05`.
