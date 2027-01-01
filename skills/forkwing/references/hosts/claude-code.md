Install the canonical directory under .claude/skills/forkwing in the project.
Check session and role settings, including any overrides. A setting alone does
not tell you which model ran. Check the model again after a switch. Confirm
permissions and available tools for each worker.

Checked on 2.1.355. A worktree worker can still write to the lead's checkout
through Bash. Assign separate files and inspect both checkouts before merging.
For tokens add up `modelUsage` in the final result. `usage` omits workers and
`modelUsage` omits interrupted responses, so report those as unknown. Stopping the
host stops ordinary worker processes. Look for detached ones yourself.
