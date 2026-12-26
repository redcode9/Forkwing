# Can cheap agents do the tickets for a strong lead?

With one agent per ticket, Forkwing cost 35% more than the agent alone in [our test with 40 tickets](backlog-check.md). In other tests a small model solved almost every ticket for a fraction of the price. So a strong model could read the list, hand clear tickets to a small one, and look at the checked result. This test asks whether that saves money without worse results.

## Rules, fixed before the first session

1. Two groups of ten Ansible tickets from SWE-bench Pro. A fixed seed drew them from the 30 that work on our computer. All of them were in earlier tests, but every way of working gets the same ones.
2. Four ways, eight sessions in Claude Code, one after the other:
   - Opus 5.6 alone.
   - Forkwing 1.8.10 with Opus 5.6 as lead and agents.
   - Forkwing with a new text: Opus 5.6 leads, and clear tickets go to agents on Haiku 5.5.
   - Haiku 5.5 alone. This is the simplest way to save money, so it has to be here.
3. A ticket is solved if the hidden tests pass. It is left clean if the test files that the agent or the reference touched load and pass as delivered. Results are worse if at least two tickets fewer are solved or left clean over both groups.
4. **Cheaper than the agent alone:** the results are not worse and the price is at least 25% lower than for Opus alone.
5. **Better than 1.8.10:** the results are not worse, the price is at least 40% lower and the time at most 10% longer.
6. **The small model is enough:** if Haiku alone is not worse than the new text, we say so. The text then only helps people who want to keep a strong model in their session.
7. A session that ends because of a limit of the account is repeated once and named. We stop starting sessions after $45 and publish every result.
8. Two groups can end the idea or justify a larger test with new tickets. They prove no advantage.
