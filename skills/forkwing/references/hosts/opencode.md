Use .opencode/skills/forkwing or a single compatible .agents/skills installation.
Check permission for the skill and the task tool separately. Supply host opencode
and effective session_model and role_model in configuration. A missing role model
inherits the supplied session setting. Preserve provider/model IDs as configured.
Use only verified scope-specific observations and authorization. Stay local on doubt.

Checked on 1.19.6. Workers share the lead's checkout, so run writers one at a time
unless their files are separate or you create worktrees. `external_directory: deny` did not stop a
shell redirect or a script. Use a system sandbox for risky commands. Stopping
`opencode run` left worker processes alive. Give long commands a timeout and check
for leftovers. Add up tokens across all exported sessions and report title calls
and rejected requests as unknown.
