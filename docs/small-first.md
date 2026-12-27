# Can a small model do every ticket first?

In [the last test](small-agents.md) a strong lead gave only half of the tickets to a small model, and that saved too little. The small model alone solved almost all of them. So the lead could hand over every ticket, check the results and do only the rest itself. This follows an old idea: ask the cheap model first and the expensive one only if the answer is not good enough ([FrugalGPT](https://arxiv.org/abs/2305.05176)).

## Result: same quality, two thirds cheaper

Ten tickets, each done twice with every way of working:

| Way of working | Solved | Left clean | Time | Cost |
|---|---:|---:|---:|---:|
| Opus alone | 19 of 20 | 20 | 51 min | $14.77 |
| Opus alone, asked for low cost | 19 of 20 | 20 | 40 min | $11.49 |
| **Forkwing, new text, asked for low cost** | **20 of 20** | **20** | **48 min** | **$4.88** |
| Forkwing 1.8.10, all Haiku | 18 of 20 | 20 | 25 min | $0.87 |
| Haiku alone | 17 of 20 | 20 | 16 min | $0.88 |

What the rules say:

- **Half the price: yes.** The new text cost 67% less than Opus alone, and the results were not worse.
- **Better than asking: yes.** It cost 58% less than Opus with the same request for low cost. That Opus started no cheap agents in either session. It was faster than Forkwing, though.
- **The small model is not enough.** Haiku alone solved three tickets fewer than the new text and Forkwing with only Haiku two. Two is just enough for our rules to call it worse. Both cost less than a fifth of the new text. If you can live with a missed ticket now and then, that is the cheapest way. "Alone" means without Forkwing: Haiku started ten agents by itself in both sessions, Opus none.

So the text is now in the skill. It works only for people who ask for low cost.

**Where the money went.** The twenty Haiku agents cost $0.46 together. The other $4.42 paid for Opus, which gave out the tickets, read every change and repaired some of them.

**What the lead found.** In both sessions Opus changed code of the small model whose tests had passed. In the second one it reported defects in six of ten tickets. One was a missing import that could crash a run with `any_errors_fatal` when a host failed. In the first one it found that a command for one management port would have reset every network interface. We did not grade the code before these repairs, so we do not know how many tickets they saved.

**The rounds differ.** In round 1 only the new text solved all ten tickets, for 44% of the price of Opus alone. In round 2 all ways except Haiku alone solved all ten. The new text cost 25% of Opus alone there, and Forkwing with only Haiku did the same for $0.38 instead of $2.12.

**What these numbers do not show.** Ten tickets, done twice, prove no advantage. All come from one project, and we knew them from earlier tests. We tested only Claude Code, with Opus 5.6 and Haiku 5.5. We called Forkwing by name. Forkwing with only Haiku was version 1.8.10, the new text a later state of the skill with other small changes. The computer was very busy with other work, so the times say little. The hidden tests do not judge how good the code is to read. A larger test with new tickets has to come next.

**One session was repeated.** The usage limit of our account cut off the first try of Forkwing with only Haiku in round 2 after six seconds, before it had cost anything. As the rules say, we ran it once more.

The [records](small-first.jsonl) have one line per session.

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

## The text that we tested

> If the user wants low cost, start all of them on the small, cheap model of the host, in Claude Code with `model: "haiku"`, hard tasks too. The check and your reading of the diffs show what it could not do. Do only that on this session's model.

## What went wrong on the way

After three graded sessions we stopped the test, because the fourth had done harm. At the end of its work, Opus alone with the request for low cost cleaned up the temporary folder that all sessions of Claude Code on a computer share. It ran `rm -r` on names that it had not made, among them the folder with the scratch files of every session. Other projects of the owner lost files.

The agent was careless, but the mistake was ours: our test allowed it. Now the shell commands of a test session can neither read nor write the scratch folders of other sessions, nor the 300 newest other files there. Older loose files, files that appear later and the file tools of the agent are not covered. We tried it with three bait folders: `rm` failed on all of them. The fourth session had finished its answer, so we graded its saved changes and did not repeat it. The first four sessions ran without this protection and the last six with it. It makes the first prompt about 3% longer. Tickets, requests, texts and rules stay the same.
