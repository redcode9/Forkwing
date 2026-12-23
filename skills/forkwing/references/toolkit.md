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

Run `python3.11 "$FW" resolve < state.json` or `python3.11 "$FW" decide < state.json` with normalized input from the project root. Confirm host permissions and isolation before acting on a spawn suggestion. For a stalled search see [repository.focus](repository.md#find-a-file-when-search-stalls). For issues and private reviews of committed changes see [review-helpers.md](review-helpers.md). For an interrupted integration see [recovery.md](recovery.md).
