# One wish, four ways

A person who cannot read code wants a browser game and starts with an empty folder. Four more people want a program for a bicycle shop, a tool that cleans a Mac, a website for a restaurant and an app for their money. We give the same words to Claude Code alone, with Forkwing, with Superpowers and with mattpocock/skills, and look at what comes out.

| All five together | Checks met | Time | Cost | Liked best by the tester |
|---|---:|---:|---:|---:|
| **Forkwing** | 79 of 80 | 37:07 | $5.04 | 1 of 5 |
| Claude Code alone | 79 of 80 | 41:16 | $5.62 | 3 of 5 |
| Superpowers | 76 of 80 | 44:17 | $5.93 | 0 of 5 |
| mattpocock/skills | 79 of 80 | 47:00 | $7.85 | 1 of 5 |

Forkwing was the fastest and cheapest over all five. Claude Code alone made the result that the tester liked best three times. One session and one tester for each wish are an example, not a proof. The testers were AI agents with Sonnet 5.6, one for each wish, and they also read what each maker told the user.

These sessions ran before Forkwing could [look at its result](look.md). In the [second round](five-again.md) Forkwing was again the fastest and cheapest, and again not the favourite.

## The game

![Four agents build the game Night Fox side by side](../assets/game.webp)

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

The first session of the game with Forkwing was cut off after 162 seconds by the usage limit of our account, so we ran it once more. The films shorten the requests, and the last part shows each step of the same job as a picture. The film of the Mac cleaner does not show the Trash being emptied, which fails in the tool by Forkwing. The [records](showcase.jsonl) have one line per session.

## The bicycle shop

A small program for products, customers, stock and invoices.

![Four agents build the program for a bicycle shop side by side](../assets/shop.webp)

| | Checks met | Time | Cost |
|---|---:|---:|---:|
| **Forkwing** | 16 of 16 | 9:08 | $0.91 |
| Superpowers | 16 of 16 | 5:43 | $0.77 |
| Claude Code alone | 16 of 16 | 6:32 | $0.78 |
| mattpocock/skills | 16 of 16 | 6:51 | $1.35 |

**The tester liked the program by Forkwing best.** It was also the slowest here, because it spent about four of its nine minutes on failed tries to start a browser.

- **Forkwing:** invoices made before you enter the name of the shop keep the name "My Bike Shop".
- **Claude Code alone:** a product that you chose but did not add is left off the invoice, without a word.
- **Superpowers:** a paid invoice can be cancelled, and a date in the future is accepted.
- **mattpocock/skills:** a wrong invoice cannot be cancelled.

## The Mac cleaner

A tool that shows what fills the disk and moves it to the Trash. We ran all four with a made-up home folder that they could not leave. They could not reach the Finder either, so a few answers come from reading the code. In all four, documents, pictures and passwords stayed as they were.

![Four agents build the Mac cleaner side by side](../assets/cleaner.webp)

| | Checks met | Time | Cost |
|---|---:|---:|---:|
| **Forkwing** | 15 of 16 | 8:05 | $1.08 |
| Claude Code alone | 15 of 16 | 6:05 | $0.90 |
| mattpocock/skills | 15 of 16 | 9:36 | $1.68 |
| Superpowers | 14 of 16 | 11:30 | $1.70 |

**The tester liked the tool by mattpocock/skills best**, then Forkwing, Claude Code alone and Superpowers. The checks that were not met:

- **Forkwing:** "Empty the Trash" never works. The first question closes and answers the second one with no.
- **Claude Code alone:** files with an accent in their name cannot be put back.
- **Superpowers:** the same fault, and it does not tell you. It cannot show the size of the Trash when macOS keeps it closed.
- **mattpocock/skills:** it cannot show the size of the Trash in that case either, or empty it, but it explains what to do.

The tester first saved a third check of Superpowers as not met, the figures of the Mac, and corrected it to met when we asked why the file and the report differed.

## The restaurant

A website with a menu, bookings and a page for the owner, in Italian and English.

![Four agents build the restaurant website side by side](../assets/restaurant.webp)

| | Checks met | Time | Cost |
|---|---:|---:|---:|
| **Forkwing** | 16 of 16 | 6:09 | $0.98 |
| Superpowers | 14 of 16 | 8:31 | $1.35 |
| mattpocock/skills | 16 of 16 | 9:56 | $1.35 |
| Claude Code alone | 16 of 16 | 10:25 | $1.29 |

**The tester liked the site by Claude Code alone best**, then Forkwing, mattpocock/skills and Superpowers. It shows the owner the seats for each hour and has a print view.

- **Forkwing:** a dish with parmesan is marked as vegetarian. In an Italian browser, the button "Annulla" opens a question where "Annulla" means the opposite.
- **Claude Code alone:** dishes with parmesan are marked as vegetarian too.
- **Superpowers:** two checks not met. A date typed on the keyboard disappears, and the names of the dishes stay Italian on the English page, which some restaurants want.
- **mattpocock/skills:** it accepts a booking for the year 2099.

## The money app

An app for income, spending and budgets that reads files from a bank.

![Four agents build the money app side by side](../assets/money.webp)

| | Checks met | Time | Cost |
|---|---:|---:|---:|
| **Forkwing** | 16 of 16 | 7:11 | $1.12 |
| Superpowers | 16 of 16 | 7:12 | $0.94 |
| Claude Code alone | 16 of 16 | 10:07 | $1.36 |
| mattpocock/skills | 16 of 16 | 10:58 | $2.08 |

**The tester liked the app by Claude Code alone best**, with Forkwing very close, then mattpocock/skills and Superpowers. It locks itself when nobody uses it and has the richest overview.

- **Forkwing:** with a PIN, it stays open when nobody uses it. It was the only one to warn about a date that can be read in two ways.
- **Claude Code alone:** a date that can be read in two ways follows the language of the browser, without a warning.
- **Superpowers:** a monthly rent is counted twice when the file from the bank has it too.
- **mattpocock/skills:** after you type a budget, the next tap is lost.

## Rules, fixed before the first session

We wrote the rules for the game first. The other four wishes came later, after the four games were built and before anybody had tested them. Their requests and checks were fixed before their first session.

1. Each wish has one [request and 16 checks](../../bench/manifests/showcase.json), the same for all four ways. The order of the four ways changes from wish to wish. Each way starts as its own documentation says: Forkwing with `/forkwing`, mattpocock/skills with its `implement` command, Superpowers by itself.
2. The model is Sonnet 5.6 in Claude Code. The sessions run one after the other, without the web, for at most 90 minutes and $15.
3. Every way gets one session, and we show the first one, whatever it looks like. A session that ends because of a limit of the account or a fault of our program is repeated once and named here.
4. A tester who does not know which way made a result uses all four and goes through the 16 checks. Some checks are not in the request, but a careful person would expect them, for example that old invoices do not change. A check that nobody can decide counts as not met, and we say so. We look at each failed check again ourselves.
5. We publish the pictures, the time, the price and all checks, also if Forkwing is not the best.
6. One session for each way and wish is an example that you can look at. It does not prove which way is better.
