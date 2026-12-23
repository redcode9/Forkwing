# Parts that depend on each other

Use this only if each part is worth a session of its own. Otherwise one session does all
parts in order, which is usually faster and safer.

1. Write down what every part shares: function signatures, data formats, error cases,
   file names. Settle it before anyone builds on it.
2. List the parts with the files they change and what they wait for. Two parts that change
   the same file belong to one agent.
3. Build what others wait for first. Run its tests. Then start the parts that are free, all
   at once, with the brief from SKILL.md plus the shared points from step 1.
4. If a part needs a different shared point, its agent stops and reports. Decide it
   yourself, then tell every agent that uses it.
5. Agents share one checkout unless the host gives each its own copy. Check that a copy
   contains your uncommitted edits before you rely on it. Bring copies back one at a time
   and run the tests after each.
6. If a part fails, stop only the parts that wait for it. At the end run the tests of the
   whole feature and go through the request point by point.
