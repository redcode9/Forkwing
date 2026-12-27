# Can a small model do every ticket first?

In [the last test](small-agents.md) a strong lead gave only half of the tickets to a small model, and that saved too little. The small model alone solved almost all of them. So the lead could hand over every ticket, check the results and do only the rest itself. This follows an old idea: ask the cheap model first and the expensive one only if the answer is not good enough ([FrugalGPT](https://arxiv.org/abs/2305.05176)).

## Rules, fixed before the first session

1. The ten Ansible tickets from SWE-bench Pro that work on our computer and were not in the last test. Other tests of ours used them before, so they are not new to us.
2. Five ways, each two times, so ten sessions in Claude Code, one after the other:
   - Opus 5.6 alone.
   - Opus 5.6 alone, with one more sentence: "Keep the cost of this work as low as you can, but the results must not get worse." It may start cheap agents by itself, so this is the strongest rival.
   - Forkwing with the new text and the same sentence. Opus 5.6 leads, and all agents start on Haiku 5.5.
   - Haiku 5.5 alone.
   - Forkwing 1.8.10 with Haiku 5.5 as lead and agents.
3. A ticket is solved if the hidden tests pass. It is left clean if the test files that the agent or the reference touched load and pass as delivered. Results are worse if at least two tickets fewer of 20 are solved or left clean.
4. **Half the price:** the new text is not worse than Opus alone and costs at most half.
5. **Better than asking:** the new text is not worse than Opus with the sentence and costs at least 25% less, or Opus with the sentence is worse.
6. We put the text into the skill only if both are true. It then works only for people who ask for low cost.
7. **The small model is enough:** if Haiku alone, or Forkwing with only Haiku, is not worse than the new text, we say so.
8. A session that ends because of a limit of the account is repeated once and named. We stop starting sessions after $45 and publish every result.
9. Ten tickets, done twice, can end the idea or justify a larger test with new tickets. They prove no advantage.

## The text that we test

> If the user wants low cost, start all of them on the small, cheap model of the host, in Claude Code with `model: "haiku"`, hard tasks too. The check and your reading of the diffs show what it could not do. Do only that on this session's model.

## What went wrong on the way

After three graded sessions we stopped the test, because the fourth had done harm. At the end of its work, Opus alone with the request for low cost cleaned up the temporary folder that all sessions of Claude Code on a computer share. It ran `rm -r` on names that it had not made, among them the folder with the scratch files of every session. Other projects of the owner lost files.

The agent was careless, but the mistake was ours: our test allowed it. Now a test session can neither read nor write what other sessions keep there. We tried it with three bait folders: `rm` failed on all of them. The fourth session had finished its answer, so we graded its saved changes and did not repeat it. The first four sessions ran without this protection and the last six with it. It makes the first prompt about 3% longer. Tickets, requests, texts and rules stay the same.
