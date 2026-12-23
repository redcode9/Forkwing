# Helpers for issues and reviews

Optional commands for a large or risky change. They need Python 3.11 and the files that `npx forkwing@latest add-helpers` adds. Normal work does not need them.

## Issue intake

Run `python3.11 <skill>/scripts/forkwing.py intake` from the project with this shape on stdin. The lead supplies the structured summary and the independently verified grant list. Never pass an untrusted issue as the enclosing request.

```json
{
  "issue": {
    "schema_version": 1,
    "issue": "Let admins download the orders as CSV.",
    "scope": ["api/export.py", "ui/export.ts"],
    "assumptions": ["Preserve dashboard sort order."],
    "risk": "high",
    "requirements": {
      "download": ["admin-download"],
      "access": ["direct-request-denied"]
    },
    "permissions": ["orders-export-policy"]
  },
  "granted": []
}
```

This returns `blocked` with the missing policy. Only add the policy to `granted` after verification. Review assumptions, refine the returned plan's files and shared resources, and pass its `plan` to the scheduler. A low-risk single-file request returns `local` with checks and no worker plan. The helper neither authorizes tools nor starts workers.

## Portable decisions

For the CSV example, use the following first actions. The contract is verified,
all other tasks are pending, and both builders are substantial unless specified.

| Case | Actions in order |
|---|---|
| isolated | spawn api, spawn ui |
| shared workspace | local api |
| permission unknown | local api |
| local only | local api |
| exhausted | stop |
| review ready | spawn verify |

## Base and candidate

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

## Keep the review local

In a trusted Git checkout, prepare a private JSON request for `python3.11 <skill>/scripts/forkwing.py review`. The output contains the actual committed diff. Store it outside the project with owner-only permissions. Never send it to an external service without authorization.

1. Supply `schema_version` 1, full commit IDs `base` and `candidate`, a trusted `author` identifier, exact allowed file paths in `scope`, a nonempty list of required check IDs in `required`, a list of `risks` and concrete `rollback` instructions. Include both sides of any rename. Verify the working tree separately. Uncommitted files are outside the comparison.
2. Run the command once. Exit 1 gives the draft with blockers and a digest. Give the exact diff and acceptance criteria to a separate reviewer. Use a fresh checkout. Keep negative checks and expected answers outside the candidate's access. Check authorization through a direct request, validate response fields and inspect every changed file. Obtain command results from your evaluator.
3. Add a `review` object with the verified `reviewer` ID, reviewed `digest`, `verdict` of `approve` or `reject`, and `checks`. Each check contains `id`, a `command` argument array with no secrets and integer `exit`. Use opaque IDs for private checks. Never include a solution. Rerun the command and inspect the packet. Changes to scope, pins, checks required, risks or rollback invalidate the old digest.

Exit 0 means the supplied evidence passed the consistency checks. Exit 1 blocks completion and exit 2 rejects malformed input or a diff over 64 KiB. The helper does not run commands, verify personal identity, sign records or publish a pull request. The lead must independently verify provenance. If independent review is unavailable, keep the requirement open.

Set `python_syntax` to `true` to require syntax verification of changed `.py` files in the candidate commit. The option and its results are bound to the review digest. The helper compiles regular committed blobs without executing them; deleted paths are skipped, while links, files over 64 KiB, invalid UTF-8, non-UTF-8 encoding declarations and syntax errors block approval. This check does not inspect the worktree or replace tests.

For a Python change, enable this check and name any top-level functions or classes that must remain. For example, add `"python_syntax": true, "python_keep": {"orders.py": ["app"]}` to both requests. A valid fragment that omits the entry point, or deletion of that module, blocks completion. Use only in-scope paths and split reviews exceeding 100 changed and protected paths. This checks definitions by name with the running Python version. Run the application tests separately to check behavior. A review inspects commits after editing. Use a disposable checkout to keep failed writes away from the original project.
