# Twenty large tickets in one session

Line 1 of [what the next version must show](../next-release.md). Before, we gave ten tickets at a time and started the request with `/forkwing`. Here one session gets all twenty, and the request does not name Forkwing. If Forkwing does not start by itself, that counts against it.

## Rules, fixed before the first session

1. The [twenty public tickets](public-check.md) in one list, with the same words for both ways: "The folder tickets/ has 20 tickets...". No request for low cost. Sonnet 5.6, the same sandbox and the same hidden tests.
2. *Alone* is Claude Code without Forkwing. *Forkwing* is the same with the candidate `5c03bd0` installed in the project.
3. Both may take three hours and cost $30. Three rounds. A new round starts only if Forkwing can still pass.
4. It passes if it solves at least as many tickets as Claude Code alone in each round, and over all three rounds either solves more or costs at most 0.6 times as much. It may not leave more projects with broken tests.
5. Every run counts. Only a session that ends at the limit of the account or by a fault of our program runs again. Both ways run side by side, so we show the time but it decides nothing.

We know these tickets from the development of Forkwing.

## First round with `5c03bd0`

[Both sessions](twenty-at-once.jsonl)

| | Solved | Clean | Price | Minutes |
|---|---:|---:|---:|---:|
| Claude Code alone | 19 | 19 | $7.40 | 31 |
| Forkwing | **20** | **20** | about $4.10 | 180, stopped at the limit |

Forkwing started by itself and gave the twenty tickets to ten agents with Haiku. The missed ticket of Claude Code alone is `cd9c4eb5a6b2bfaf`, where the hidden test accepts only one way to call a helper. It also left four broken tests in the project of `f8ef34672b961a95`.

**The price in the data is too low.** The session reported $2.95 after one hour and then went on with more checks until the limit of three hours. It never reported again. We calculated the rest from its tokens: $0.81 for reading and keeping the context, and about $0.33 for written words, if each turn wrote as much as before. So we count $4.10, 0.55 times the price of Claude Code alone.

**The time is bad.** All work was done after about one hour. Then the lead started each check in the background and slept ten minutes each time. Other programs kept the computer busy too, so each check took long. The round counts as passed, because time decides nothing here. But nobody wants to wait three hours, so the instructions now say: run the check in the foreground and never wait with `sleep`.

## New start with the version for the release

*Written after the first round, before any session of the new version.* The release will also have the repaired waiting rule and the parts for local models. So the three rounds start again with that version. Claude Code alone does not depend on our version, so its first round stays. The rules stay the same, with one more: Forkwing may not run into the limit of three hours. For a session that goes on after its report we calculate the rest of the price as above.

The version for these rounds is `0eddff5`.

### First round with the version for the release

[Both sessions](twenty-at-once-2.jsonl) · `SKILL.md` and `check.py` are the same in 1.13.0.

| | Solved | Clean | Price | Minutes |
|---|---:|---:|---:|---:|
| Claude Code alone | 19 | 19 | $7.40 | 31 |
| Forkwing | **20** | **20** | **$3.14** | 69 |

**Passed.** Forkwing started by itself, used ten agents with Haiku and cost 0.42 times the price of Claude Code alone. The session ended by itself, so its price is complete. It took more than twice as long. Other programs kept the computer busy, so the times are rough. Rounds two and three are not run yet, and one round can be luck.
