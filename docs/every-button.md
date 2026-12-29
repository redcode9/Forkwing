# Does every button work?

In saved results of our [earlier tests](new-programs.md) we found buttons that did nothing. The agent had opened the page and looked at it, but had never pressed them. Now `look.py` names the buttons that no visit has pressed, says when a field cuts off what was typed, and can tap twice quickly. The guide for new programs asks the agent to press each kind of button once. The text of the skill is a little shorter, and the agent says in its report what it changed after the last look.

We built this from faults in old programs. Only new programs can show that it helps.

## Rules, fixed before the wishes were written

1. Twelve new wishes with 14 checks each, sets 9 and 10. Two agents that do not know this change write them after this commit. The skill does not change after that.
2. Each wish is built once with the new version and once with Forkwing 1.10.1, at the same moment on the same computer. Sonnet 5.6 in Claude Code.
3. A session that ends because of a limit of the account or a fault of our program is repeated once, with its partner. Every other result counts.
4. Two testers judge each wish as in the last test: random letters, messages without sentences about tests, the 14 checks, and a favourite or "equal". If they disagree about a check, a third tester decides.
5. A third reader who knows neither the change nor the checks uses every button, link and field of both programs once and lists what does nothing, does the wrong thing or loses what was typed ([instructions](../bench/manifests/hunter.md), written after the first two pairs were built and before anybody judged a program). We try each reported fault again ourselves before we count it.
6. We keep the change only if all of this is true:
   - **Fewer faults:** the new version has fewer confirmed faults of rule 5 over all twelve wishes, and fewer in more wishes than it has more.
   - **Not less right:** it meets at least as many checks.
   - **Not less liked:** it is the favourite at least as often as 1.10.1 is.
   - **Still fast:** its total time and its total price are at most 15% higher.
7. We publish the result in any case.

Claude Code alone is not part of this round, so it says nothing about other ways of working. Twelve pairs can show a large difference only.
