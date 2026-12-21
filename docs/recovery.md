# Integration recovery

Integration stages file contents before replacing targets and checks the target set before writing. If a replacement fails after another file was installed, the task is blocked and installed files are left in place. Inspect the workspace and reconcile the partial changes before replanning; automatic rollback could overwrite a later edit.

Patches contain text file contents only. Deletions and renames are not supported. Existing targets are rechecked immediately before replacement, but there is a race between that check and replacement: concurrent writers must be stopped during integration. New targets use exclusive creation. A process crash between file replacements can also leave partial changes, so inspect the workspace before restoring a checkpoint.
