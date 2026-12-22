Validate result fields, attempt, evidence references, actual diff including
renames, generated files, links and shared contracts. Integrate one patch at
a time in stable topological order after checking base and current workspace.
On divergence replan only affected branches. Never reset, stash or overwrite
user edits. Recheck each criterion locally and run final regression and negative
tests. Map each criterion to evidence or a limitation. Clean only owned resources.

## Compare a bug with its fix

Freeze checks outside the candidate workspace. Run the same checks against the base and candidate in separate clean copies. Use the actual diff for changed paths. Include both ends of a rename. Count an assertion against the expected behavior as `fail`. A timeout, missing dependency or unrelated error cannot reproduce the bug.

The optional `assess` command accepts a trusted lead's record on stdin. Keep the requirement mapping from intake. Include at least one regression that fails on the base. Protected directories cover all descendants. Here the isolation check caught a tenant leak. A separate legacy failure already existed. Pin both Git revisions and the SHA-256 of the fixed evaluator before collecting results. The example uses placeholder hashes.

```json
{
  "schema_version": 1,
  "requirements": {"tenant": ["isolation"]},
  "regressions": ["isolation"],
  "controls": ["legacy"],
  "pins": {"base":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "candidate":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb", "suite":"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"},
  "base": {"revision":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "suite":"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc",
           "checks":{"isolation":"fail", "legacy":"fail"}},
  "candidate": {"revision":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb", "suite":"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc",
                "checks":{"isolation":"pass", "legacy":"fail"}},
  "implementation": ["app.py"],
  "protected": ["check.py"],
  "changed": ["app.py"]
}
```

The command returns exit 0 for consistent passing evidence, 1 for a blocked result and 2 for invalid input. It cannot authenticate records or inspect a changed test's intent. Keep the original evaluator protected. Review new tests separately. Never let a worker select its own criteria or certify its result.
