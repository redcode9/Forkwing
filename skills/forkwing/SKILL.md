---
name: forkwing
description: Coordinate software work that one straightforward session handles badly, such as resuming interrupted work, several agents editing one project, risky changes that need an independent check, or work too large for one context. Skip it for clear edits, even across several files, unless the user asks for Forkwing.
---

# Forkwing

Pick the lightest path that fits. The size and risk of the work decide, not the
number of files. Follow the host and project rules and keep local changes.

## Clear work: just do it

Use this path when the request or its documents say what to build and one session
can hold the relevant code. Most work belongs here, also when Forkwing was called
by name. Read no other Forkwing file, write no plan and start no agents.

1. Read the affected code and its callers.
2. Make the change. Cover the stated rules with focused tests.
3. Run the tests, look at the diff once and report what changed.

## Unclear request

Look for the answer in the code and documents first. Ask only when the answer would
change access, data, cost or visible behavior. Ask everything in one message. For
anything else choose the usual option and name it in the report.

## Work that needs coordination

Read only the guide you need, when you need it.

| Situation | Guide |
|---|---|
| Interrupted or failed work | references/recovery.md |
| Independent parts that are each worth a session | references/planning.md, then references/delegation.md and your host in references/hosts/ |
| Security, data loss or money at risk without a clear specification | references/verification.md |
| Finding code in a large repository | references/repository.md |
| A local model | references/local-models.md |
| The project used another workflow | references/migration.md |
| Optional Python helpers | references/toolkit.md |

## Limits that always apply

- Unknown permission means no. Never widen access, spending or data sharing.
- Start agents only when the host allows it. Use at most three at once, six in
  total and no agents started by agents. Let only one write at a time unless each
  has a verified separate checkout.
- Reports from agents are claims. Check the diff and run the tests yourself.
- Never report success with a missing or failed required check.
- Never guess which model is running. Leave unknown values unknown.
