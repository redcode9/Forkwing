# Replay the Forkwing pictures

Run from this checkout with Git and Python 3.11.

```sh
python3.11 -m bench.demo.visuals
python3.11 -m unittest tests.integration.test_readme -v
```

The first command [draws the eight animations](../../bench/demo/visuals.py). The second fails if a replay, a record or a number in the captions changes. The animations stop on the complete result, and with reduced motion they show it at once. The films repeat, and with reduced motion the page shows their last picture. The [paper](../../bench/demo/paper.py) and the birds are drawn by code, the two fonts are [free](../../bench/demo/fonts/OFL.txt).

## The list and its agents

[Animation](hero.svg) · Run `python3.11 -m bench.demo.tickets`

[The script](../../bench/demo/tickets.py) builds a small shop in a temporary Git repository. It gives one agent's name to each ticket with its own file and one more to the two tickets for `orders.py`. Then it applies six prepared edits, runs nine real tests, applies one prepared fix and runs them again.

| Step | Tests |
|---|---|
| Six edits applied | 8 of 9 pass. A regular user can download the export |
| Export fixed | 9 of 9 pass, one diff over five files |

No agent or model runs. The names show the split that the skill asks for. The replay cannot show that a real agent splits the work this way or finds the mistake. The names, files and test results come from the replay. We drew how fast each lane fills, so it says nothing about speed.

The same script also replays what is not in the pictures: two agents that save the same file (`same_file`, one edit is lost) and a test that was already red (`two_red`, reported as OLD FAIL, not as new).

## The old test and the empty run

[Animation](cart.svg) shows the first step · Run `python3.11 -m bench.demo.tickets` and read `old_test` for all three

The script changes `price()` to return text and updates its test. That test passes.
[Forkwing](../../skills/forkwing/scripts/check.py) also runs `test_cart.py` because
`cart.py` calls `price()`. The cart tries to add text to a number.

| Step | Command given to the checker | Result |
|---|---|---|
| Price format changed | `python3 -m unittest test_prices` | NEW FAIL in `test_cart.py`, TypeError |
| Cart repaired, filter misspelled | `--alone "python3 -m unittest -k test_totla test_cart"` | `Result: 1 NOT RUN`, exit 1 |
| Full check | `python3 -m unittest test_prices` | Both tests pass |

The filter misses `test_total`. Python prints `Ran 0 tests` and `OK`.
Forkwing prints `ran no tests`. No model runs. [Which changes the checker missed](../tests/check-patches.md)

## The gate

[Animation](gate.svg) · Run `python3.11 -m bench.demo.tickets` and read `stopped`

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/a01fc8af67dad2ee9731dd7c228aef70e35c53dd34a08e77c70eb217f91c6721/docs/assets/gate.svg" width="640" alt="Forkwing asks the agent to test all changes together. The tests pass and the agent finishes."></p>

The script repairs the prices and the cart in one go, tests only the prices as a task of its own and then calls the gate the way Claude Code does when an agent wants to finish.

| Step | Exit status of the gate |
|---|---|
| The task was tested alone | 2, "nobody tested all changes together" |
| `check.py --all` passed | 0 |

No agent or model runs. In Claude Code the gate stops an agent once. It cannot force it to repair anything.

## The charts

| Picture | Records | Method |
|---|---|---|
| [Twelve programs](twelve.svg) | [new-programs.jsonl](../tests/new-programs.jsonl), third round | [Twelve new wishes](../tests/new-programs.md) |
| [Five programs](five.svg) | [five-again.jsonl](../tests/five-again.jsonl) | [Second round](../tests/five-again.md) |
| [Receipts](receipts.svg) | [small-first.jsonl](../tests/small-first.jsonl) | [A small model first](../tests/small-first.md) |
| [Twenty public tickets](public.svg) | [public-check.jsonl](../tests/public-check.jsonl) | [Public tickets](../tests/public-check.md) |
| [Tapes](tape.svg) | [40](../tests/backlog-check-4.jsonl), [12](../tests/shared-check-2.jsonl) and [13](../tests/shared-check.jsonl) tickets | [40](../tests/backlog-check.md), [12](../tests/shared-check-2.md) and [13](../tests/shared-check.md) tickets |

The first ribbon uses the two `low-now` records at `b16fa77`, with the shipped checker. Haiku started every ticket and Sonnet checked the work. The other four ribbons use the original comparison. In the twelve-program chart Forkwing is the way called `guide` in the records. The lines on the receipts are decoration, their number follows the price.

### Twelve programs and five programs

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/twelve.svg" width="830" alt="Animated chart. Two paper birds pull ribbons as long as the work took. Forkwing needed 59 minutes and $9.86 for twelve programs, Claude Code alone 75 minutes and $11.53. A heart stands for each time a tester liked a program best: 17 of 24 for Forkwing, 7 for Claude Code alone."></p>

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/five.svg" width="830" alt="Animated chart. Four paper birds pull ribbons as long as five programs took. Forkwing 23 minutes, $3.73 and 2 of 10 hearts. mattpocock/skills 42 minutes, $8.03 and 1 heart. Superpowers 44 minutes, $5.23 and 1 heart. Claude Code alone 52 minutes, $5.88 and 6 hearts."></p>

### Two more ticket lists

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/receipts.svg" width="830" alt="Five till receipts, each exactly as long as its price, for ten tickets done twice. Opus alone $14.77 with 19 of 20 solved. Opus, asked for low cost, $11.49 with 19. Forkwing, asked for low cost, $4.88 with 20. Forkwing with only Haiku $0.87 with 18. Haiku alone $0.88 with 17."></p>

On [ten tickets twice](../tests/small-first.md), we asked both Opus and Forkwing to keep costs low. Opus with the same sentence was faster, 40 minutes against 48.

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/tape.svg" width="830" alt="Three folded paper tapes with the minutes for 65 real tickets. Forkwing 36, 35 and 9. Claude Code alone 38, 41 and 21. Superpowers 70, 46 and 26. The parts are 40 new tickets, 12 new ones done twice and 13 that were mostly known."></p>

Each workflow missed one of 65 tickets. On the [40 new tickets](../tests/backlog-check.md), Forkwing's time lead over Claude Code alone was too small to count and it cost more, $11.74 against $8.70.

## The films

The programs in the films were built by real sessions. Except for the pictures of the four growing games, no film shows a session at work. We started the finished programs again later in a closed folder with made-up data, used them with a script and took a picture after each step. The paper, the captions, the moving point, the birds and the red circles were added afterwards, and the films enlarge or crop some parts so that a phone can show them.

The notes show the first words of each request, five to eight numbered points followed. Full requests: [family tree and freezer](../../bench/manifests/home.json), [bakery and café](../../bench/manifests/work.json), [game](../../bench/manifests/showcase.json).

> family-tree: At the last family party nobody could say how we are all related. Please make me a family tree program…

> shift-rota: I manage a bakery with a few employees and making the work plan every week costs me my Sunday…

> cafe-orders: I run a small café and our paper slips get lost between the tables and the kitchen…

> game: I want to make a small browser game and I start with an empty folder. I cannot read code…

- [Three programs](wishes.webp): the family tree, the shift planner and the café orders that Forkwing built in the [test with twelve wishes](../tests/new-programs.md). With our made-up bakery the planner leaves five places empty and says so.
- [One game, four ways](race.webp): pictures taken while four sessions worked, played faster, then the same keys in all four games. From the [first comparison](../tests/showcase.md#the-game). A clock stands where a game had no picture yet. The unfinished game of Claude Code alone gave a black picture for a while, and the clock stands for that too.
- [It tries what it built](look.webp) and [the clumsy user](clumsy.webp): two programs from the test with twelve wishes, each as it was before and after the repair.

### Is every question there?

<p align="center"><picture><source media="(prefers-reduced-motion: reduce)" srcset="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/look-still.webp"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/look.webp" width="830" alt="The family tree on desktop and phone. A repair replaces object HTMLLabelElement with the missing question."></picture></p>

### One request, four ways

<p align="center"><picture><source media="(prefers-reduced-motion: reduce)" srcset="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/race-still.webp"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/race.webp" width="830" alt="Film. The same request for a small browser game goes to four agents. Four clocks run until the first pictures of the games appear, then the same keys play all four games. Forkwing took 6:33 and $0.94, Claude Code alone 8:07 and $1.29, Superpowers 11:21 and $1.18, mattpocock/skills 9:39 and $1.40. The tester liked the game by Claude Code alone best."></picture></p>

### What happens if you forget to save?

<p align="center"><picture><source media="(prefers-reduced-motion: reduce)" srcset="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/clumsy-still.webp"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/260469a3521923e59e44e9f190cf0e48ebaf697d740ea596627341c7f9aba491/docs/assets/clumsy.webp" width="830" alt="Film. The clumsy user changes a number in the freezer list from 3 to 6, forgets to save, goes elsewhere and comes back. In the program as first built the number is 3 again, without a word. After the repair the 6 is still there."></picture></p>

**Where the two "before" programs come from.** During the test a script copied the project folder of each session whenever it changed, and named the copy after the seconds since the start. Nothing was rebuilt. The session log holds the whole text of `web/app.js` that the session wrote, and its hash is the one of the copy in the film. Times are UTC on 28 December 2026.

| Program | Copy in the film | SHA-256 of `web/app.js` | Written | What the session said, before it repaired it |
|---|---|---|---|---|
| Family tree | 273 seconds | `c45bed4e37e7b975b5498ec45572e47d1494b4aae98449d564b5d20802bf3cbc` | 04:17:49 | 04:19:38, "Found one visible bug, the stray "[object HTMLLabelElement]" in the form, which hides the "other parent" choice." |
| Freezer list | 134 seconds | `3b27a5a0b116e2d477084c73947a1f021cc0aebc854807ea6c5cf5e8a852d167` | 04:45:20 | 04:46:44, "A changed number is also lost if you leave without pressing Save, so changes will now save by themselves." |

The "after" programs are the delivered ones, so they also hold the other repairs of the session. For the family tree the copy is the first saved version. Before the session named the line, it had made two small repairs elsewhere.

The family tree session had looked for "sara", added the child "Nina" and typed a year in phone size, then it named the line. The film does the same in two sizes and also types a date that does not exist. The freezer session named the lost number after it had looked at pictures of the page. The steps of the clumsy user are ours, to show what it meant.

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
