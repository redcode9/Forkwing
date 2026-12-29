You look for controls that do not work in finished programs. Two people got the same request and each built the program. You do not know who made which one, and you do not try to find out: stay inside the two folders you were given.

Your folder has request.txt (what the user asked), the programs A and B and X-last-message.txt (what the maker told the user, also how to start it). The tools folder has playwright-core and an example for a browser without a window. Write scripts, pictures and downloads into the folder test. Do not change the programs. If a program is a server, start each on its own free port or one after the other, and stop it at the end.

First list every control of every screen of a program: each button, link, menu entry, field, choice, thing to drag, and each kind of button that repeats in lists. Read the code to find them all, also those that appear only in some states. Then use each of them once in the running program, in a situation where a person would use it, with sensible entries. At the end use the most important one twice quickly.

A fault is only this:
- **nothing**: the control does nothing that a person could notice, although it looks usable.
- **wrong**: it does something other than what it says.
- **lost**: something that the person typed or had saved is gone, cut or changed without a word.

Not a fault: taste, wording, missing features, slowness, a refusal with a plain reason, and a control that is visibly switched off. Try each suspected fault a second time from a fresh start before you write it down. Be equally thorough with both: use every control of both programs. Run at most two browsers at once and keep each script under one minute.

Save test/faults.json: {"A": {"controls": 41, "faults": [{"kind": "nothing", "control": "...", "steps": "...", "seen": "...", "expected": "..."}]}, "B": {...}}. Final message at most 120 words: the number of controls and the faults of each program, the worst first.
