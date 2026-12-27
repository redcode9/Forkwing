# One wish, four ways

A person who cannot read code wants a browser game and starts with an empty folder. Four more people want a program for a bicycle shop, a tool that cleans a Mac, a website for a restaurant and an app for their money. We give the same words to Claude Code alone, with Forkwing, with Superpowers and with mattpocock/skills, and look at what comes out.

## The game

![Four agents build the game Night Fox side by side](assets/game.webp)

| | Checks met | Time | Cost |
|---|---:|---:|---:|
| **Forkwing** | 16 of 16 | 6:33 | $0.94 |
| Claude Code alone | 16 of 16 | 8:07 | $1.29 |
| mattpocock/skills | 16 of 16 | 9:39 | $1.40 |
| Superpowers | 16 of 16 | 11:21 | $1.18 |

All four games work. A program won each of them from start to end with key presses only. Forkwing was the fastest and cheapest this time. It started no other agents, because the wish was one job.

**The tester liked the game by Claude Code alone best**, for its moving platforms and its gate that opens with enough fireflies. The checks did not cover these faults:

- **Forkwing:** the small text for the sound sits on the moon and is hard to read. On a phone the sound button looks the same when the sound is off.
- **Claude Code alone:** a message covers the points for a moment, and the fox stops after a pause until you press the arrow again.
- **Superpowers:** water costs a life, which nobody asked for.
- **mattpocock/skills:** you can win the whole game by holding the right arrow.

The first session with Forkwing was cut off after 162 seconds by the usage limit of our account, so we ran it once more. The film shortens the request. The [records](showcase.jsonl) have one line per session.

## Rules, fixed before the first session

We wrote the rules for the game first. The other four wishes came later, after the four games were built and before anybody had tested them. Their requests and checks were fixed before their first session.

1. Each wish has one [request and 16 checks](../bench/manifests/showcase.json), the same for all four ways. The order of the four ways changes from wish to wish. Each way starts as its own documentation says: Forkwing with `/forkwing`, mattpocock/skills with its `implement` command, Superpowers by itself.
2. The model is Sonnet 5.6 in Claude Code. The sessions run one after the other, without the web, for at most 90 minutes and $15.
3. Every way gets one session, and we show the first one, whatever it looks like. A session that ends because of a limit of the account or a fault of our program is repeated once and named here.
4. A tester who does not know which way made a result uses all four and goes through the 16 checks. Some checks are not in the request, but a careful person would expect them, for example that old invoices do not change. A check that nobody can decide counts as not met, and we say so. We look at each failed check again ourselves.
5. We publish the pictures, the time, the price and all checks, also if Forkwing is not the best.
6. One session for each way and wish is an example that you can look at. It does not prove which way is better.
