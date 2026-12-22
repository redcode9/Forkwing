---
name: forkwing
description: Plan, implement, review and verify software changes. Use for coding tasks that may benefit from model-aware delegation, parallel work or coordinated review, and when explicitly asked to use Forkwing.
---

# Forkwing

Use only for software work. Preserve local changes and follow the host and project rules.
State the outcome, constraints, acceptance checks and smallest useful test.
Block dependent edits when an access, spending or data permission is missing.
For one low-risk edit, inspect the source, edit locally, run the focused check and review
the diff. Skip the registry and delegation.

For larger changes, read references/planning.md. Resolve shared contracts first.
Load just the matching file under references/hosts/ (codex.md, claude-code.md,
opencode.md or generic.md). For scoped reads see references/repository.md.
If available, run python3.11 <skill>/scripts/forkwing.py resolve or decide from the
project root with normalized JSON on stdin. The helper advises. You own all actions.
For a host using Ollama, LM Studio or llama.cpp, follow references/local-models.md.
When permitted, match the observed model against the local catalog and use the
returned read size for focused context. Never send local catalog contents upstream.
For a scheduled worker, use handoff to send only the assigned task and constraints.
For large test logs use failures with the original exit status. Read references/toolkit.md
when using either command. Without Python follow the same rules manually.

Before spawning read references/delegation.md. Unknown permission means stay local.
Without verified isolation serialize writers. Keep at most three active children,
six starts including reviews and retries, depth one, respecting tighter limits.
Reevaluate after every result. For trouble read references/recovery.md.
Before accepting work read references/verification.md. Run final integrated tests.
Report outcome, files, evidence including failures and skipped checks, risks,
delegation reasons, inherited context and which limits the host actually enforced.

For a committed change, the optional review command produces a private diff
packet. Follow references/verification.md. Never publish it implicitly.
