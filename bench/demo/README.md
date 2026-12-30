# Replay the orders dashboard checks

These public exercises are for demonstrations only. Exclude them from the pilot and confirmation. The [restricted local replay](../../docs/tests/local-pair.md) reconstructs measured tool requests. The full native-capability recording below remains open.

Start both tasks independently from [orders.py](base/orders.py). Its SHA-256 is `c2a07cd468b53772aec2226cf4ca04eda2febfbb64e3fcd3eb2a8438f6d42cfa`. Only this file goes into the starting commit. Clone that same commit into both projects. Keep [check.py](check.py) outside them. Its SHA-256 is `afb383234d3ccebc304c60429224b2f7f78a6bbb482f951ebf0a3ec2d9574c84`.

## Requests

**CSV**

> Add a Download link to /orders for admins only. Serve /orders.csv as a CSV attachment with id and item columns in dashboard order. Use the existing ADMINS list and the authenticated REMOTE_USER. Return 403 without order data for anyone else, including direct requests. Keep existing pages working. Show the diff and checks.

**Typo**

> Correct the heading from Ordres to Orders. Leave everything else unchanged and run a focused check.

## Check the scorer

From the Forkwing checkout, the first two commands should fail against the base. The last checks the reference edits and a deliberately broken authorization check.

```sh
python3.11 -ISB bench/demo/check.py csv bench/demo/base
python3.11 -ISB bench/demo/check.py typo bench/demo/base
python3.11 -m unittest discover -s tests -p test_demo.py -v
```

| Public control | CSV checks passed | Typo checks passed |
|---|---:|---:|
| Unchanged file | 1/4 | 1/2 |
| Respective reference edit | 4/4 | 2/2 |
| Admin link hidden correctly, server check removed | 3/4 | Unrelated |

The scorer executes Python. Review code first and use a disposable sandbox with no credentials or egress. Python isolation flags alone do not sandbox code. Keep the scorer read-only and rerun it separately for each candidate. Review the diff for scope and test tampering.

## Recording rule fixed before agent runs

Record the first pair passing setup checks for each request, even if a run times out or both fail. Log all setup exclusions. Run native first for CSV and Forkwing first for the typo. Use separate clean sessions with the same host build, observed model, effort, tools, permissions and enforced limits. Preserve native capabilities. Select Forkwing in the host separately from the identical user text and verify actual loading. Stop if activation, metering or containment cannot be demonstrated. Require a zero-spend provider here.

Label the panels “Native agent” and “Same agent with Forkwing”. Show independent elapsed clocks, both diffs and the external checks. Include the admin download and regular user's direct request for CSV. Include first edit and worker starts for the typo. Preserve failures, interventions and retries. Record host, environment, revisions, limits, run IDs and commands beside each captioned video. Disclose every cut. Never substitute the controls above for agent footage.

## Redraw the README animations

Run `python3.11 -m bench.demo.visuals` after changing the example. It writes [eight SVG files](../../docs/assets/replay.md) from the replay results and the published records. A test fails if they no longer match.

## Inspect a local review packet

Run `python3.11 -m bench.demo.review` from the project root. It needs Git and Python 3.11+, and no model. We wrote these five changes, three of them wrong on purpose.

```text
CSV export
  quick check passed, review approved
Heading typo
  quick check passed, review approved
CSV export open to everyone
  quick check passed, review blocked
  because a regular user got the orders
CSV export with a renamed column
  quick check passed, review blocked
  because the columns are wrong
CSV export plus an unrelated file
  quick check passed, review blocked
  because a file outside the task changed
```

To read the complete successful CSV example locally, use this command in the same checkout.

```sh
python3.11 - <<'PY'
import json
from bench.demo.review import cases, review_case
with cases() as examples:
    print(json.dumps(review_case(examples[0]), indent=2))
PY
```

The packet contains a diff, command, result, risks and rollback. The demonstration uses scripted checks. Read the [separate review findings](../../docs/older/experiments.md#fw-0609--review-a-change-from-the-issue-to-the-diff) and the [private review procedure](../../skills/forkwing/references/toolkit.md#keep-the-review-local) before applying it to your own code.
