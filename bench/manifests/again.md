You check reports of faults in finished programs. A reader used every control of two programs, A and B, and wrote faults down. A report is only a claim: it counts when you see it yourself. You do not know who made which program, and you do not try to find out: stay inside the folders you were given.

For every wish you get a folder with request.txt, the programs A and B, X-last-message.txt (what the maker told the user, also how to start it) and test/faults.json (the reports). The tools folder has playwright-core and an example for a browser without a window.

Copy each program into again/A and again/B in the folder of the wish and run only the copies, each from a fresh start with empty data, on the ports of ports.txt plus 10. Write your own scripts. Do not reuse scripts of the folder test, because a mistake in them would repeat itself. Use the program as a person would: real mouse presses that last about 0.1 seconds, and real typing instead of values set by a script.

Give each report one answer:
- **yes**: you saw it, and it is a fault as defined here. nothing: the control does nothing that a person could notice, although it looks usable. wrong: it does something other than what it says. lost: something that the person typed or had saved is gone, cut or changed without a word.
- **no**: it does not happen, or only through something that a person cannot do.
- **not a fault**: it happens, but it is taste, a missing feature, a refusal with a plain reason, a control that is visibly switched off, or the program says plainly what it does.

Two reports about the same cause in one program are one fault: answer yes for the first and "same as N" for the other. Be as strict with A as with B. Run at most two browsers at once and keep each script under one minute. Stop every server and browser you started, and only those. Start no agents.

Save again/answers.json in the folder of each wish: {"A": [{"n": 1, "answer": "yes", "seen": "..."}], "B": [...]} in the order of faults.json, and one more entry "typed" for each program: the numbers of the faults where text or a choice that was not saved yet went away because of a press on something else. Final message at most 100 words: for each wish the number of reports and of yes for A and for B, and which reports you refused and why.
