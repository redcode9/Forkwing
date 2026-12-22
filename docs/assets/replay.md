# Replay the README examples

Run from this checkout with Git and Python 3.11. The original cases also run on [1.4.0](https://github.com/redcode9/Forkwing/tree/v1.4.0). The public examples were recorded on 22 December 2026 on macOS with Git 2.54.0 and Python 3.11.18. Use the same input files on another machine to check the decisions and responses.

```sh
python3.11 -m bench.demo.readme
python3.11 -m unittest discover -s tests -p test_readme.py -v
```

The README animations are [tickets.svg](tickets.svg) and [refused.svg](refused.svg). `python3.11 -m bench.demo.visuals` [draws both](../../bench/demo/visuals.py) from the replay. They play three times and stop on the complete result. With reduced motion they show that result at once.

The [replay](../../bench/demo/readme.py) prints the data behind each visual. The [checks](../../tests/integration/test_readme.py) fail if those results change. These silent, captioned illustrations use fixed synthetic inputs. They reconstruct the CLI outputs and application responses. There is no live agent footage, model ranking or measured speedup. Display durations give readers time to inspect the results. The labels below identify the reproducible cases in the JSON output.

## Six tickets

[Animation](tickets.svg) · Run `python3.11 -m bench.demo.tickets`

[The script](../../bench/demo/tickets.py) builds a small shop in a temporary Git repository. It gives an agent's name to each ticket with its own file and leaves two tickets for `orders.py` with the lead. Then it applies six prepared edits, runs nine real tests, applies one prepared fix and runs them again.

| Step | Tests |
|---|---|
| Six edits applied | 8 of 9 pass. A regular user can download the export |
| Export fixed | 9 of 9 pass, one diff over five files |

No agent or model runs. The names show the split that the skill asks for. The replay cannot show that a real agent splits the work this way or finds the mistake.

## File ownership

[12-second animation](file-ownership.gif) · Run `plan`

Request: Add an orders CSV endpoint and a dashboard link. Start with [the planning fixture](../../tests/fixtures/state.json). The first scene uses two independent files. The next two scenes replay a variation where both edits need the same file.

| Input | Helper output |
|---|---|
| Separate writes with verified isolation | Suggest spawning API and UI subagents for `api/export.py` and `ui/export.ts` |
| Add orders.py to both write lists | Keep API local |
| Mark API running | Wait |
| Mark API verified | Handle UI locally |

The animated branches show the lead assigning work under the proposed plan. The host must support and authorize delegation. A planning call never starts a worker. For a single typo, [intake](../../skills/forkwing/references/planning.md#from-an-issue-to-a-check) can skip the worker plan entirely.

## Direct request

[Animation](refused.svg) · [19-second video](direct-request.mp4) · [Still](direct-request.png) · Runs `access.authorization bypass` and `access.csv`

Use the [CSV request and base](../../bench/demo/README.md). Select the two controls that differ only in the authorization guard. Each includes the same download link for admins. The displayed code is shortened pseudocode. The responses come from calling the WSGI app directly. The dashboard illustrations reproduce its content and link visibility.

| Candidate | Admin | Regular user | Packet |
|---|---|---|---|
| d6a74fee97 | 200 and two rows | 200 and two rows | Block |
| a10d4c35b1 | 200 and two rows | 403 and no rows | Pass |

## Timeout

[14-second video](timeout.mp4) · [Still](timeout.png) · Runs `retry.complete` and `retry.gap`

Request: Explain the [export ledger](../../tests/fixtures/ledger.json) before and after removing event 3. The diagram expands the synthetic 13 ms timeline for readability. All three receipts total 15 input and six output tokens. After deletion the timeline, pending checks and usage are unknown. No host bill or token savings were measured.
