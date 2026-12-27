# Can cheap agents do the tickets for a strong lead?

With one agent per ticket, Forkwing cost 35% more than the agent alone in [our test with 40 tickets](backlog-check.md). In other tests a small model solved almost every ticket for a fraction of the price. So a strong model could read the list, hand clear tickets to a small one, and look at the checked result. This test asks whether that saves money without worse results.

## Result: cheaper, but not by enough

| Way of working | Solved | Left clean | Time | Cost |
|---|---:|---:|---:|---:|
| Opus alone | 20 of 20 | 20 | 62 min | $13.19 |
| Forkwing 1.8.10, all Opus | 20 of 20 | 20 | 42 min | $14.47 |
| Forkwing, new text with Haiku agents | 20 of 20 | 20 | 40 min | $10.53 |
| Haiku alone | 19 of 20 | 18 | 12 min | $0.59 |

"Alone" means without Forkwing. Haiku started ten agents on its own, one per ticket. Opus did all tickets itself.

What the rules say:

- **Not cheap enough next to the agent alone.** The new text cost 20% less than Opus alone. We had asked for 25%.
- **Not cheap enough next to 1.8.10.** It cost 27% less. We had asked for 40%.
- **Haiku alone left more damage.** It missed one ticket and left old tests broken in two others. That makes two tickets fewer left clean, which our rules call worse. It is only just worse, and it cost 18 times less than the new text.

So we did not put the new text into the skill.

**Why it saved so little.** The lead gave only 10 of the 20 tickets to Haiku. Those ten agents cost $0.13 together. The other $10.40 went to the lead and ten Opus agents. Yet Haiku alone solved 9 of the 10 tickets that the lead kept for Opus, though in one of them it left old tests broken. Maybe the lead was too careful, or our text did not say clearly enough which ticket is too hard for a small model.

The lead also did not simply take Haiku's work. After reading it, it changed files itself in 7 of the 10 Haiku tickets. That work is part of the $10.40. We do not know whether the hidden tests needed these changes.

**What we try next.** Let the small model do every ticket first, and look at what the check finds. This is an idea and not a result.

**What these numbers do not show.** The computer was very busy with other work, so the times say little. About 10 of the 62 minutes of Opus alone passed with nothing running. There was one session for each way and group, and all tickets come from one project. The hidden tests also do not judge how good the code is to read.

**One session was repeated.** The usage limit of our account cut off the first try of Opus alone in group 2, after $4.11. It had already solved all ten tickets and left them clean. As the rules say, we ran it once more, and only the second try, for $5.70, is in the table. With the first one the new text would be only 9% cheaper than Opus alone.

The [records](small-agents.jsonl) have one line per session.

## The text that we tested

> A task that says exactly what to build goes to a small, cheap model of the host, in Claude Code `model: "haiku"`. Keep this session's model for access, money, stored data and tasks that leave room for design, or if the user wants one model.

For what is still broken after one round of repairs, it said: "What a small model could not repair, do on this session's model." It no longer told the lead to fix small leftovers itself.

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
