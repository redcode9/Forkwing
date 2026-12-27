# Replay the README examples

Run from this checkout with Git and Python 3.11. The original cases also run on [1.4.0](https://github.com/redcode9/Forkwing/tree/v1.4.0). The public examples were recorded on 22 December 2026 on macOS with Git 2.54.0 and Python 3.11.18. Use the same input files on another machine to check the decisions and responses.

```sh
python3.11 -m bench.demo.readme
python3.11 -m unittest discover -s tests -p test_readme.py -v
```

The README animations are [tickets.svg](tickets.svg), [same-file.svg](same-file.svg), [refused.svg](refused.svg), [old-test.svg](old-test.svg), [already-red.svg](already-red.svg), [session.svg](session.svg), [minutes.svg](minutes.svg), [prices.svg](prices.svg) and [banner.svg](banner.svg). `python3.11 -m bench.demo.visuals` [draws all nine](../../bench/demo/visuals.py). The first five come from the replay. The real session comes from [recorded times](../session-lanes.jsonl). The minutes come from the published records of three checks, with [13](../shared-check.md), [12](../shared-check-2.md) and [40](../backlog-check.md#fourth-result-faster-than-superpowers-by-our-rule-level-with-the-agent-alone) tickets. The prices come from the [test with a small model](../small-first.md). The banner moves the parts of [one picture](banner.webp), which joins the logo with paper birds from an image generator. The scenes play three times, the charts play once, and all stop on the complete result. With reduced motion they show that result at once.

The [replay](../../bench/demo/readme.py) prints the data behind each visual. The [checks](../../tests/integration/test_readme.py) fail if those results change. These silent, captioned illustrations use fixed synthetic inputs. They reconstruct the CLI outputs and application responses. The replays contain no live agent footage, model ranking or measured speedup. Only minutes.svg and session.svg show measured time, and prices.svg shows measured cost. Display durations give readers time to inspect the results. The labels below identify the reproducible cases in the JSON output.

## Six tickets

[Animation](tickets.svg) · Run `python3.11 -m bench.demo.tickets`

[The script](../../bench/demo/tickets.py) builds a small shop in a temporary Git repository. It gives an agent's name to each ticket with its own file and one more to the two tickets for `orders.py`. Then it applies six prepared edits, runs nine real tests, applies one prepared fix and runs them again.

| Step | Tests |
|---|---|
| Six edits applied | 8 of 9 pass. A regular user can download the export |
| Export fixed | 9 of 9 pass, one diff over five files |

No agent or model runs. The names show the split that the skill asks for. The replay cannot show that a real agent splits the work this way or finds the mistake.

## Same file

[Animation](same-file.svg) · Run `python3.11 -m bench.demo.tickets` and read `same_file`

The same script saves the two tickets for `orders.py` in two ways, after the other four tickets are done. First each edit starts from its own copy of the old file, and the second copy replaces the first. Then both edits go into one file, one after the other.

| Way | Page | Tests |
|---|---|---|
| Two copies, the last save wins | Heading Ordres, total 792 | 8 of 9 pass. The heading test fails |
| One agent, both edits | Heading Orders, total 792 | 9 of 9 pass |

No agent or model runs. Agents that edit one shared file with small replacements may avoid this loss.

## Old test

[Animation](old-test.svg) · Run `python3.11 -m bench.demo.tickets` and read `old_test`

The same script makes one prepared edit to `prices.py` and to its test, then runs [check.py](../../skills/forkwing/scripts/check.py) with that one test. `cart.py` uses `prices.py`, so the check also runs `test_cart.py`. The words OK, NEW FAIL and TypeError come from its output, which we shortened.

| Step | `test_prices` | `test_cart.py`, not named in the command |
|---|---|---|
| Price format changed | OK | NEW FAIL, TypeError |
| Cart repaired | OK | Nothing new fails |

No agent or model runs. [What the check found in real results, and its limits](../result-quality.md#old-tests-that-no-agent-ran)

## Two red tests

[Animation](already-red.svg) · Run `python3.11 -m bench.demo.tickets` and read `two_red`

The same script starts from a commit where `test_tax` and `test_search` already fail. One prepared edit repairs the search and another breaks the signup. Then it runs [check.py](../../skills/forkwing/scripts/check.py) with all three tests. The check repeats only the failing ones on the last commit. The verdicts and the result line come from its output, which we shortened.

| Test | Last commit | Now | Verdict | After the signup is repaired |
|---|---|---|---|---|
| `test_tax` | Fails | Fails | OLD FAIL | OLD FAIL |
| `test_signup` | Passes | Fails | NEW FAIL | OK |
| `test_search` | Not run by the check | Passes | OK | OK |

No agent or model runs.

## Real session

[Animation](session.svg) · Times of the six Forkwing sessions from the [test on 30 known tickets](../papers.md#result-faster-than-184-not-proven-against-the-agent-alone), in [session-lanes.jsonl](../session-lanes.jsonl)

We show the third fastest of the six, next to the median. An agent's bar goes from its call to its last message. In this session ten agents worked for 13:27 in total, within 2:22. The lead took 0:40 before and 2:08 after them. The agent alone needed 8:05 for the same ten tickets in the same round, less than the ten agents together, because it reads the project only once. In the other five sessions the agents did 10 to 21 minutes of work within 2:10 to 6:04.

## File ownership

[12-second animation](file-ownership.gif) · Run `plan`

Request: Add an orders CSV endpoint and a dashboard link. Start with [the planning fixture](../../tests/fixtures/state.json). The first scene uses two independent files. The next two scenes replay a variation where both edits need the same file.

| Input | Helper output |
|---|---|
| Separate writes with verified isolation | Suggest spawning API and UI subagents for `api/export.py` and `ui/export.ts` |
| Add orders.py to both write lists | Keep API local |
| Mark API running | Wait |
| Mark API verified | Handle UI locally |

The animated branches show the lead assigning work under the proposed plan. The host must support and authorize delegation. A planning call never starts a worker. For a single typo, [intake](../../skills/forkwing/references/review-helpers.md#issue-intake) can skip the worker plan entirely.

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
