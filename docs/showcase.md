# One wish, four ways

A person who cannot read code wants a browser game and starts with an empty folder. Four more people want a program for a bicycle shop, a tool that cleans a Mac, a website for a restaurant and an app for their money. We give the same words to Claude Code alone, with Forkwing, with Superpowers and with mattpocock/skills, and look at what comes out.

## Rules, fixed before the first session

We wrote the rules for the game first. The other four wishes came later, after the four games were built and before anybody had tested them. Their requests and checks were fixed before their first session.

1. Each wish has one [request and 16 checks](../bench/manifests/showcase.json), the same for all four ways. The order of the four ways changes from wish to wish. Each way starts as its own documentation says: Forkwing with `/forkwing`, mattpocock/skills with its `implement` command, Superpowers by itself.
2. The model is Sonnet 5.6 in Claude Code. The sessions run one after the other, without the web, for at most 90 minutes and $15.
3. Every way gets one session, and we show the first one, whatever it looks like. A session that ends because of a limit of the account or a fault of our program is repeated once and named here.
4. A tester who does not know which way made a result uses all four and goes through the 16 checks. Some checks are not in the request, but a careful person would expect them, for example that old invoices do not change. A check that nobody can decide counts as not met, and we say so. We look at each failed check again ourselves.
5. We publish the pictures, the time, the price and all checks, also if Forkwing is not the best.
6. One session for each way and wish is an example that you can look at. It does not prove which way is better.
