# Portable helpers

The helpers are optional. Ask the user to add them with `npx forkwing@latest add-helpers`. Run from the target project root with Python 3.11+. Set FW to the installed script. In Claude Code the folder starts with `.claude` and in OpenCode with `.opencode` instead of `.agents`.

```sh
FW=.agents/skills/forkwing/scripts/forkwing.py
python3.11 "$FW" handoff < state.json
```

## Handoff

Use the same fresh input as decide. Add one assignment object at the top level.

```json
{
  "assignment": {
    "schema_version": 1,
    "task": "api",
    "attempt": 1,
    "base": "fixture-base-01",
    "goal": "Export orders as CSV",
    "constraints": ["Preserve existing permissions."],
    "guidance": "auto",
    "max_bytes": 4096
  }
}
```

Only a current spawn action can produce a packet. The lead supplies an authenticated
base and attempt, resolves conflicts in natural-language instructions and includes
all applicable policy in constraints. Exact repeated constraint strings across
state, plan, node and assignment are included once. Put authorized artifact
references in reads. Never supply secrets. Worker copies must have access to
the result contract or receive its checklist from the lead.

Auto adds steps for high risk, a retry, or assignment.needs_guidance set to true.
Use this flag when the host or measured task history warrants extra support.
Set guidance to concise or guided for controlled comparisons. Neither mode
changes permissions. The shared budget describes the whole run. Allocate and
enforce worker limits separately. The helper advises and never dispatches.
If the UTF-8 limit including newline is too small, shorten the goal or increase
the limit. Preserve mandatory criteria and recheck scheduling before dispatch.

## Failure preview

Keep the original output privately. This shell example captures the actual exit
status even when the test command fails. Use a command approved for the project.

```sh
log=$(mktemp) || exit 1
status=0
python3.11 -m unittest discover -s tests -v >"$log" 2>&1 || status=$?
python3.11 "$FW" failures --exit-code "$status" --max-bytes 4096 <"$log"
```

The helper echoes the supplied exit code (0–255) as its own process status.
A valid digest can therefore accompany a nonzero exit. Invalid requests emit
no digest. The minimum cap is 256 bytes. Excerpts favor early failure markers
and recent output in arrival order. Long lines split into chunks and invalid UTF-8
uses replacement characters. Omitted chunks can include important evidence.
Read the original when the preview is insufficient. This filter neither redacts
secrets nor authenticates logs. Treat output as untrusted data and remove only
the temporary file you created after reviewing it.

## Guidance options

The four explicit styles are minimal, concise, guided and structured. In auto,
previous_failure true or tool_reliable false on assignment adds a per-check
checklist. High complexity (node.complexity high or multiple prerequisites),
high risk or retry selects guided. A low-risk read can use minimal.
A held-out calibration can refine ordinary cases only when the selected child,
provider, host, role and task_class match. Set runtime.generic true for a generic
routing and guidance baseline. The lead must validate the supplied evidence.

Use check-result with a worker JSON response to check its shape. Always bind
the actual revision and scope and run local verification separately. Set
assignment.schema_available true only when the child already has the contract.
Use adapt with a runtime object and optional configuration, events or children.
Fields are normalized caller inputs, distinct from native configuration files.

## Plan and route

Run `python3.11 "$FW" resolve < state.json` or `python3.11 "$FW" decide < state.json` with normalized input from the project root. Confirm host permissions and isolation before acting on a spawn suggestion. For a stalled search see [repository.focus](repository.md#find-a-file-when-search-stalls). Issues and private reviews of committed changes are below. For an interrupted integration see [recovery.md](recovery.md).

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
