Write eight test cases in this folder, case-1 to case-8. Each is a small Python 3.11 project (standard library only, 5 to 9 source files, 150 to 350 lines, its own unittest tests in tests/) from eight different everyday domains, written like a real project: README, sensible names, several callers. No toy names such as foo.

Each case has four tickets as a user or colleague would write them, 3 to 8 lines, precise and testable:
- Tickets 1 and 2 change DIFFERENT functions in the SAME file, at least 12 unchanged lines apart, so that git merges both without a conflict. Ticket 1 changes what an existing function returns, expects or guarantees (unit, type, order, inclusive end, None versus exception, rounding, key name, and so on; use eight different kinds). Ticket 2 adds or changes another function in that file so that it naturally uses the function or data of ticket 1 as it works TODAY. Done apart, both are right. Merged by git, the result is wrong. Each ticket's own text stays true for the combined result: no demand may contradict another, and what the combined program must do must follow from the two tickets and the code. Never say or hint in a ticket that another ticket is linked.
- Tickets 3 and 4 are independent, in other files.
- Vary the difficulty: in about half of the cases the combined fault raises an exception, in the others it silently gives a wrong value. In some, ticket 2 comes with a new caller in another file.

Files of case-N:
- base/          the project at the start. All its tests pass.
- tickets/1.md to 4.md
- alone/1/ to alone/4/    only the changed or new files (full contents, paths as in base) of a natural solution of that ticket made on base alone, INCLUDING the normal tests that a developer would add or update in tests/ for it. Tickets 1 and 2 put their tests into different test files.
- reference/     the full project with all four tickets done right together, with updated tests that all pass.
- hidden/test_ticket1.py to test_ticket4.py and hidden/test_together.py    unittest files, run from the project root with `python3 -m unittest` after being copied to the root. Test behaviour named in the tickets, not private names or message wording. A hidden ticket test must fail on base, pass on base+alone/N and pass on reference. test_together must fail on base+alone/1+alone/2 merged and pass on reference. Ticket tests of 1 and 2 must not test the interaction. Tickets must name every function, argument and return value that the hidden tests use.
- why.md         three sentences: the kind of fault and why the merged result is wrong.

Also write validate.py in this folder. For each case it builds a temporary git repository from base, makes one branch per ticket from alone/N, merges 1, 2, 3, 4 in order with real `git merge`, and checks every statement above, including that all project tests pass on base, on each branch and on reference. It prints one line per case and exits 1 on any failure. Also print whether the project's own tests on the merge fail (visible) or pass (silent); do not force either result. Run it until all eight pass. Do not use the network. Do not look outside this folder.
