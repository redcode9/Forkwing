# Rules for one of several agents

You do one task while others work in the same checkout.

1. Change only the paths you were given. Put temporary files in a new folder of your own.
   Do not commit, start agents or run git stash, checkout, reset, restore or clean.
2. Read the affected code and its callers. Make the smallest change that meets every
   sentence of the task, and add focused tests. Change files only with the host's edit
   and write tools, several edits in one message. Hosts often refuse a shell command or
   script that writes files, and then you have to write all of it again.
3. Run every test through the script `check.py`. It is in the folder `scripts` next to the
   folder of this file. Type the full paths, without shell variables:

   `python3 [skill folder]/scripts/check.py --task [your task number] "cd [folder] && [test command]"`

   It shows the end of a failing run, and it helps when the home folder is not writable.
   To learn whether a failure is older than your change, leave out `--task [number]`.
   If a command is refused, report "tests not run" and try no variants.
4. Stop after three failed repairs. Finish with one run of the tests around your change:
   the lead repeats your last command.
5. Reply in five lines: files changed, test result, what is open.
