# The same five programs again, rules fixed before the first session

In the [first comparison](showcase.md) Forkwing was the fastest and cheapest, but testers liked its result best in only one of five wishes. Since then it [looks at what it built](look.md). Does it now make the best result too?

1. The five wishes, their checks, the model and the limits stay as they were ([set 1](../bench/manifests/showcase.json)). Sonnet 5.6 in Claude Code.
2. Forkwing 1.9.0, Claude Code alone, Superpowers 7.1.0 and mattpocock/skills 1.3.2 start each wish at the same moment on the same computer. One session each.
3. A session that ends because of a limit of the account or a fault of our program is repeated once, together with the other three. Every other result counts, also a bad one.
4. Two testers judge each wish. They are AI agents with Sonnet 5.6. They get the programs with random letters, different for each tester, and the messages of the makers without sentences about tests or about whether somebody saw the result. Each names one favourite or "equal", which counts for nobody.
5. We say that Forkwing makes the best result here only if all of this is true:
   - it is the favourite in at least 5 of the 10 judgements, and more often than each of the others,
   - no other meets more checks in total over both testers,
   - its total time and its total price are not higher than those of Claude Code alone.
6. We publish the result in any case.

**A limit that we know before:** we improved Forkwing after we had read the faults of the first round. So it may have an advantage on these five wishes. The rules for the improvement name no wish, and the wishes of the tests in between were new. One session for each side is an example, not a proof.
