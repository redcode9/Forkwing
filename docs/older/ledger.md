# Explain an offline run

From a development checkout with Python 3.11+, run

```sh
python3.11 skills/forkwing/scripts/forkwing.py explain < tests/fixtures/ledger.json
```

The [example](../../tests/fixtures/ledger.json) shows call 2 timing out. Call 3 retries its task and passes the denial check. Calls 1 and 2 have checks without passing evidence in their own attempts. The three receipts report 15 input tokens including three cached tokens, plus six output tokens. This synthetic trace demonstrates accounting only.

## Private ledger v1

Keep the input private. The trusted recorder supplies a run ID, `schema_version` 1 and an independently retained `event_count`. Every event carries a unique consecutive `seq` starting at 1, elapsed milliseconds `ms`, a call ID and a kind. Sequence determines replay order. A truncated recorder that also loses its expected count cannot detect missing tail events.

* `start` binds a new call to a task, attempt number starting at 1, active parent call or null, observed model and effort (null if unknown), scope and expected check IDs. Use one task ID across retries. Checks name tool invocations without arguments.
* `check` reports a declared check and outcome of `pass`, `fail` or `denied`. Only a pass clears that check for that attempt.
* `finish`, `failed`, `timeout` or `cancelled` closes the call. Supply a distinct receipt and exclusive token deltas in input, cached input, output order. Exclude child usage from parent receipts. Leave absent evidence null.

The report replaces identifiers with call numbers and omits source, paths, scope, model names and free text. Pending lists call numbers. A sequence gap suppresses the timeline and totals. An open call or incomplete receipt suppresses totals. Duplicate receipts and malformed transitions fail. A valid replay cannot prove receipt provenance, identify an omitted worker outside the manifest or authorize spend.
