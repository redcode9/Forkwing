# Rules for one of several agents

You do one task while others work in the same checkout.

1. Change only the paths you were given. Put temporary files in a new folder of your own
   inside the project and delete it at the end. Do not commit, start agents or run git stash, checkout, reset, restore or clean.
2. Read the affected code and its callers. If the project has something similar, read that too
   and do it the same way. Make the smallest change that meets every sentence of the task:
   no check, call, argument or option that nobody asked for. Add focused tests.
3. Write plain commands: no `$` names, no loops, no `NAME=value` in front, no
   `python3 -c`, `node -e` or `<<`. A host refuses what it cannot read. Longer code goes into a file that you
   write with the edit tool. A variable for tests: `--env NAME VALUE --`
   before the quoted test command of rule 4.
4. Run every test through the script `check.py`. It is in the folder `scripts` next to the
   folder of this file. Type the full paths, without shell variables:

   `python3 [skill folder]/scripts/check.py --task [your task number] "cd [folder] && [test command]"`

   Outside Git, omit `--task [number]` and give the lead the command.
   To learn whether a failure is older than your change, write `--alone` instead of
   `--task [number]`.
   If a command is refused, report "tests not run" and try no variants.
5. After two failed repairs in a row, hand the task back to the lead with the error.
   Finish with one run of the tests around your change. The lead repeats your last command.
6. In five lines, report files changed, test result and open work. In Git end with this line,
   with the full path: "Old tests that use this change have not run yet. Lead, when all
   agents are done run: python3 [skill folder]/scripts/check.py --all"
