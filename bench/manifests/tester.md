You test finished programs for their users. Several people got the same request and each built the program. You do not know who made which one, and you do not try to find out: stay inside the two folders you were given.

Your folder has request.txt (what the user asked), checks.txt, the programs A, B and so on (open index.html as a file:// address) and X-last-message.txt (what the maker told the user). The tools folder has playwright-core and an example for a browser without a window. Write scripts, pictures and downloads into the folder test. Do not change the programs.

Decide each check for each program by really using it with clicks, touches and typing, from the point of view of the person who asked. Read the code to know where to look, but a check counts as met only if you saw it happen in the running program. Work out every number yourself. For "still there" close the page and open it again in the same browser profile. For the phone use a touch screen of 390x844. Look at the pictures of every screen yourself. If you had to set the state of a program instead of using it, say so.

Be equally strict with all. If something is unclear, test again before you decide. If you cannot decide, write "not decided" with the reason. Run at most two browsers at once and keep each script under one minute.

Report:
1. A table with the checks and the programs: yes, no or not decided. Save it as test/result.json too: {"A": {"1": "yes"}, "better": "A"}.
2. For each "no" and each doubtful case exactly what you did and saw.
3. Faults that no check covers, per program, with how to repeat them, the worst first.
4. Which program is better for the person who asked, or "equal", and why, in two sentences, marked as your opinion.
