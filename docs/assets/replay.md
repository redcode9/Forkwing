# Replay the README pictures

Run from this checkout with Git and Python 3.11.

```sh
python3.11 -m bench.demo.visuals
python3.11 -m unittest tests.integration.test_readme -v
```

The first command [draws the six animations](../../bench/demo/visuals.py). The second fails if a replay, a record or a number in the README changes. The animations stop on the complete result, and with reduced motion they show it at once. The films repeat, and with reduced motion the page shows their last picture. The [paper](../../bench/demo/paper.py) and the birds are drawn by code, the two fonts are [free](../../bench/demo/fonts/OFL.txt).

## The list that becomes a page

[Animation](hero.svg) · Run `python3.11 -m bench.demo.tickets`

[The script](../../bench/demo/tickets.py) builds a small shop in a temporary Git repository. It gives one agent's name to each ticket with its own file and one more to the two tickets for `orders.py`. Then it applies six prepared edits, runs nine real tests, applies one prepared fix and runs them again.

| Step | Tests |
|---|---|
| Six edits applied | 8 of 9 pass. A regular user can download the export |
| Export fixed | 9 of 9 pass, one diff over five files |

No agent or model runs. The names show the split that the skill asks for. The replay cannot show that a real agent splits the work this way or finds the mistake. The values on the page come from the replay, the page itself is drawn.

The same script also replays what is not in the pictures: two agents that save the same file (`same_file`, one edit is lost) and a test that was already red (`two_red`, reported as OLD FAIL, not as new).

## The old test

[Animation](cart.svg) · Run `python3.11 -m bench.demo.tickets` and read `old_test`

The script makes one prepared edit to `prices.py` and to its test, then runs [check.py](../../skills/forkwing/scripts/check.py) with that one test. `cart.py` uses `prices.py`, so the check also runs `test_cart.py`.

| Step | `test_prices` | `test_cart.py`, not named in the command |
|---|---|---|
| Price format changed | OK | NEW FAIL, TypeError |
| Cart repaired | OK | Nothing new fails |

No agent or model runs. [What the check found in real results, and its limits](../result-quality.md#old-tests-that-no-agent-ran)

## The charts

| Picture | Records | Method |
|---|---|---|
| [Twelve programs](twelve.svg) | [new-programs.jsonl](../new-programs.jsonl), third round | [Twelve new wishes](../new-programs.md) |
| [Five programs](five.svg) | [five-again.jsonl](../five-again.jsonl) | [Second round](../five-again.md) |
| [Receipts](receipts.svg) | [small-first.jsonl](../small-first.jsonl) | [A small model first](../small-first.md) |
| [Tapes](tape.svg) | [40](../backlog-check-4.jsonl), [12](../shared-check-2.jsonl) and [13](../shared-check.jsonl) tickets | [40](../backlog-check.md), [12](../shared-check-2.md) and [13](../shared-check.md) tickets |

In the twelve-program chart Forkwing is the way called `guide` in the records. The lines on the receipts are decoration, their number follows the price.

## The films

The programs in the films were built by real sessions. We started them again later in a closed folder with made-up data, used them with a script and took a picture after each step. The paper, the captions, the moving point and the red circles were added afterwards.

- [Three wishes](wishes.webp): the family tree, the shift planner and the café orders that Forkwing built in the [test with twelve wishes](../new-programs.md). The notes show the start of each wish, a little shortened. Full words: [family tree](../../bench/manifests/home.json), [bakery and café](../../bench/manifests/work.json).
- [One game, four ways](race.webp): pictures taken while four sessions worked, played faster, then the same keys in all four games. From the [first comparison](../showcase.md#the-game).
- [It uses what it built](look.webp): the family tree as it was before and after Forkwing looked at it, saved during the session. The session named the line `[object HTMLLabelElement]` itself and repaired it. The film visits the same form again with a script, it does not show the session's own browser.
- [The clumsy user](clumsy.webp): the freezer list from the same test, before and after the session wrote that a changed number is lost if you leave without saving.

## File ownership

[12-second animation](file-ownership.gif) · Run `plan`

Request: Add an orders CSV endpoint and a dashboard link. Start with [the planning fixture](../../tests/fixtures/state.json). The first scene uses two independent files. The next two scenes replay a variation where both edits need the same file.

| Input | Helper output |
|---|---|
| Separate writes with verified isolation | Suggest spawning API and UI subagents for `api/export.py` and `ui/export.ts` |
| Add orders.py to both write lists | Keep API local |
| Mark API running | Wait |
| Mark API verified | Handle UI locally |

The animated branches show the lead assigning work under the proposed plan. The host must support and authorize delegation. A planning call never starts a worker. For a single typo, [intake](../../skills/forkwing/references/toolkit.md#issue-intake) can skip the worker plan entirely.

## Direct request

[19-second video](direct-request.mp4) · [Still](direct-request.png) · Runs `access.authorization bypass` and `access.csv`

Use the [CSV request and base](../../bench/demo/README.md). Select the two controls that differ only in the authorization guard. Each includes the same download link for admins. The displayed code is shortened pseudocode. The responses come from calling the WSGI app directly. The dashboard illustrations reproduce its content and link visibility.

| Candidate | Admin | Regular user | Packet |
|---|---|---|---|
| d6a74fee97 | 200 and two rows | 200 and two rows | Block |
| a10d4c35b1 | 200 and two rows | 403 and no rows | Pass |

## Timeout

[14-second video](timeout.mp4) · [Still](timeout.png) · Runs `retry.complete` and `retry.gap`

Request: Explain the [export ledger](../../tests/fixtures/ledger.json) before and after removing event 3. The diagram expands the synthetic 13 ms timeline for readability. All three receipts total 15 input and six output tokens. After deletion the timeline, pending checks and usage are unknown. No host bill or token savings were measured.
