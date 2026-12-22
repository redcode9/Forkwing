---
name: forkwing
description: Plan, implement, review and verify software changes. Use for coding tasks that may benefit from model-aware delegation, parallel work or coordinated review, and when explicitly asked to use Forkwing.
---

# Forkwing

Use only for software work. Preserve local changes and follow the host and project rules.
Define the acceptance checks. Stop if permission, privacy or budget is unclear.
For one small edit, read the target, edit locally, check the diff and run a focused test.
If the file is unknown, search for a literal from the request within approved paths.
After an unchanged search, switch strategy or clarify. See references/repository.md
for repository.focus. Never replace a file with a fragment.

For larger changes, read references/planning.md and the matching host guide under
references/hosts/. Resolve shared contracts first. The optional Python helpers in
references/toolkit.md advise on routing, handoffs and failures. Follow the same
rules manually without Python. For local models read references/local-models.md.
Keep catalogs private. Use an isolated checkout for risky edits.

Before spawning read references/delegation.md. Unknown permission means stay local.
Without verified isolation serialize writers. Keep at most three active children,
six starts including reviews and retries, depth one, respecting tighter limits.
Reevaluate after every result. For trouble read references/recovery.md.

Before accepting work read references/verification.md. Check Python syntax and
required entry points for changed modules. Run integrated tests. Never declare
success with missing or failed required checks. Report files, evidence, remaining
risks, delegation reasons, inherited context and enforced limits. Keep review
packets private. If the project used another workflow read references/migration.md.
