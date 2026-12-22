---
name: forkwing
description: Coordinate software work that one straightforward session handles badly, such as resuming interrupted work, several agents editing one project, risky changes that need an independent check, or work too large for one context. Skip it for clear edits, even across several files, unless the user asks for Forkwing.
---

# Forkwing

Pick the lightest path that fits. The size and risk of the work decide, not the
number of files. Follow the host and project rules. Keep local changes, and check
what is really there before you continue someone's work.

## Clear work: just do it

Use this path when the request or its documents say what to build and one session
can hold the relevant code. Most work belongs here, also when Forkwing was called
by name. Read no other Forkwing file, write no plan and start no agents, unless the
user asks for them.

1. Read the affected code and its callers.
2. Make the change. Cover the stated rules with focused tests. If it affects access,
   money or stored data, also test what must be refused and what must not change.
3. Run the tests, look at the diff once and report what changed.

## Unclear request

Look for the answer in the code and documents first. Ask only when the possible
answers lead to materially different access, data, cost or behavior. Ask everything
in one message. For anything else choose the usual option and name it in the report.

## Work that needs coordination

Read only the guide you need, when you need it.

| Situation | Guide |
|---|---|
| Interrupted or failed work | references/recovery.md |
| Independent parts that are each worth a session | references/planning.md, then references/delegation.md and your host in references/hosts/ |
| Hard to undo, such as a migration or deletion of real data, or security and money without a clear specification | references/verification.md |
| A targeted search does not find the code | references/repository.md |
| A local model | references/local-models.md |
| The project used another workflow | references/migration.md |
| Optional Python helpers | references/toolkit.md |

Commands under `scripts/` exist only if the user added the optional helpers. Without
them follow the same steps by hand. Do not install them yourself.

## Limits that always apply

- Unknown permission means no. Never widen access, spending or data sharing.
- Start agents only when the host allows it. Use at most three at once, six in
  total and no agents started by agents. Let only one write at a time unless each
  has a verified separate checkout.
- Reports from agents are claims. Check the diff and run the tests yourself.
- Never report success with a missing or failed required check.
- Never guess which model is running. Leave unknown values unknown.
