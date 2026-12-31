# Small lists without extra agents

In the test on [one shared file](same-file.md) Forkwing started three agents for four tiny tickets in 6 of 8 lists. It cost 2.2 times as much as Claude Code alone, for the same result. The new instructions (`af9a4ec`) tell the lead to do up to five small tasks itself, one after the other. Six or more tasks, or two long ones, are still shared out.

## Rules, fixed before the lists were finished

1. Eight new small projects with lists of three to eight tickets, six in Python and two in JavaScript. An agent that did not see our instructions writes them. Every ticket has a hidden test, and one more hidden test covers old behaviour that must survive.
2. Three ways, two rounds each, Sonnet 5.6 in Claude Code: Claude Code alone, Forkwing with the old instructions (1.12.1) and Forkwing with the new ones. Same words, same limits.
3. A list is right if all of its hidden tests pass.
4. The new instructions stay only if all of this is true:
   - over both rounds they get at most one list less right than each of the other two ways;
   - they cost at most 1.25 times as much as Claude Code alone;
   - they cost at most 0.75 times as much as the old instructions.
5. After that, one round of the [twenty larger tickets](public-check.md) at low cost with the new instructions must solve at least 18 and stay within the prices that the old instructions had there ($1.77 to $2.72, or the highest price of the [repeated runs](repeat.md)).
6. Every run counts. Only a session that ends at the limit of the account or by a fault of our program runs again. We publish all of it. If a rule fails, the old instructions stay until a better change passes with other new lists.

The eight lists were finished and closed before the first session. A second agent found two hidden tests unfair (list 4 asked for a copied record, list 8 for an exact decimal number). We repaired both before the first session. Checksum of all files of the lists: `5d00612b95e7e4029478ed522516088ad0b2dc04f666d9176a39c098ee4e21bc`.
