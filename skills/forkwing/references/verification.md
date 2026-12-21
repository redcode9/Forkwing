Validate result fields, attempt, evidence references, actual diff including
renames, generated files, links and shared contracts. Integrate one patch at
a time in stable topological order after checking base and current workspace.
On divergence replan only affected branches. Never reset, stash or overwrite
user edits. Recheck each criterion locally and run final regression and negative
tests. Map each criterion to evidence or a limitation. Clean only owned resources.
