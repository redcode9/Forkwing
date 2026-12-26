# Does Forkwing work in Codex with a real model?

So far we checked Codex with scripted answers only. This small test asks a real model. It compares nothing and cannot show that Forkwing is better or faster in Codex.

## What we saw before the first session

We let Codex 0.179.0 send its first request to a server on our own computer, without any model.

- The whole skill arrives if the request starts with `$forkwing`.
- Codex tells the model not to start agents unless the user, an `AGENTS.md` or a skill asks for them.
- At most four agents work at once, and the lead is one of them.
- Codex always adds the personal `~/.codex/AGENTS.md`, also with `--ignore-user-config`. Ours has rules for agents, so the test uses an empty Codex home and an empty home folder. The agents may write there, which a normal sandbox forbids.

## Rules, fixed before any session

1. **Sessions.** Four, one after the other, each with three Ansible tickets. The groups are drawn at random from the 12 of an [earlier test](final-check.md). The [manifest](../bench/manifests/codex-check.json) fixes them.
2. **Setup.** The skill of version 1.8.10, called with `$forkwing`, in `codex exec` 0.179.0 with `gpt-6.3-astra` at medium effort and the normal `workspace-write` sandbox.
3. **Three questions per session.** Did the lead start at least two agents that reported back? Did it run the complete check, which also looks for old tests, and see its result? Did the session end normally? We read this from the saved session of every agent.
4. **Works in Codex** means yes to all three in all four sessions. Otherwise we publish how many did, say why the others did not, and repair that first.
5. We also publish solved tickets, time, tokens and cost at the list price of the API. The sessions use a ChatGPT plan, so nobody pays that price. No more start if the next session could pass $25.
6. After the first session we may repair the test program, but not the skill or these rules. A session stopped by a limit of the account, the network or this computer is repeated and listed.

**Limits, known before.** Four sessions, one model, one project, and tickets that we know. Codex does not stop an agent from reading other files of this computer, and some hold solutions. We search the logs for that and publish what we find.
