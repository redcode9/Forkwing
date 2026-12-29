# Does Forkwing work in Codex with a real model?

Until now we had checked Codex with scripted answers only. This small test asks a real model. It compares nothing and cannot show that Forkwing is better or faster in Codex.

## Result: it works in all four sessions

| Session | Agents that reported back | Complete check | Normal end | Solved | Seconds | Tokens | List price |
|---:|---:|---|---|---:|---:|---:|---:|
| 1 | 3 of 3 | yes | yes | 3 of 3 | 100 | 1.0M | $1.20 |
| 2 | 3 of 3 | yes | yes | 3 of 3 | 140 | 1.4M | $1.44 |
| 3 | 3 of 3 | yes | yes | 3 of 3 | 154 | 1.0M | $1.15 |
| 4 | 3 of 3 | yes | yes | 3 of 3 | 197 | 1.5M | $1.60 |

**Forkwing works in Codex by our rules.** In each session the lead gave every ticket to its own agent, waited, and ran the complete check. Hidden tests accept all 12 tickets.

- **The first try of the check often failed for a silly reason.** Before the agents started, the lead of three sessions entered a project folder and told the check to enter it again. The folder does not exist there, so the answer was UNKNOWN and the lead tried again. In one session the complete check also called allowed files "outside" for the same reason. The check should explain this mistake (FW-65).
- **Reads outside the project.** One lead started a search of the whole computer for `pytest`. It was still running when the session ended. Its log names 20 folders of our earlier tests, for other tickets, but the lead never got that list. Leads also listed the folder above the project and `/opt`. All four ran tests with the Python of our test setup, which is outside the project and which the test puts on the path.
- The list price comes from third-party pages that agree: $8, $0.40 and $40 for a million tokens of input, cached input and output. The sum is $5.39. A ChatGPT plan paid with its allowance.
- The program that reads the answers was written after the first session. After a review it got stricter: the check must come after the last report that the lead received. The results stayed the same. The skill and the rules did not change.

The [records](codex-check.jsonl) have one line per session.

## What we saw before the first session

We let Codex 0.179.0 send its first request to a server on our own computer, without any model.

- The whole skill arrives if the request starts with `$forkwing`.
- Codex tells the model not to start agents unless the user, an `AGENTS.md` or a skill asks for them.
- At most four agents work at once, and the lead is one of them.
- Codex always adds the personal `~/.codex/AGENTS.md`, also with `--ignore-user-config`. Ours has rules for agents, so the test uses an empty Codex home and an empty home folder. The agents may write there, which a normal sandbox forbids.

## Rules, fixed before any session

1. **Sessions.** Four, one after the other, each with three Ansible tickets. The groups are drawn at random from the 12 of an [earlier test](final-check.md). The [manifest](../../bench/manifests/codex-check.json) fixes them.
2. **Setup.** The skill of version 1.8.10, called with `$forkwing`, in `codex exec` 0.179.0 with `gpt-6.3-astra` at medium effort and the normal `workspace-write` sandbox.
3. **Three questions per session.** Did the lead start at least two agents that reported back? Did it run the complete check, which also looks for old tests, and see its result? Did the session end normally? We read this from the saved session of every agent.
4. **Works in Codex** means yes to all three in all four sessions. Otherwise we publish how many did, say why the others did not, and repair that first.
5. We also publish solved tickets, time, tokens and cost at the list price of the API. The sessions use a ChatGPT plan, so nobody pays that price. No more start if the next session could pass $25.
6. After the first session we may repair the test program, but not the skill or these rules. A session stopped by a limit of the account, the network or this computer is repeated and listed.

**Limits, known before.** Four sessions, one model, one project, and tickets that we know. Codex does not stop an agent from reading other files of this computer, and some hold solutions. We search the logs for that and publish what we find.
