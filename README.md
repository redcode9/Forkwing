<p align="center"><a href="https://github.com/redcode9/Forkwing"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/3ea24c3794c5f44ae20c384c6a6711cb68efe796fe9f253f9d597d2a1efb3e2a/docs/assets/banner.svg" width="900" alt="Forkwing. Six paper birds fly behind a lime lead bird."></a></p>

<p align="center">
  <a href="https://www.npmjs.com/package/forkwing"><img src="https://img.shields.io/npm/v/forkwing?logo=npm&amp;label=npm&amp;color=cb3837" alt="npm version"></a>
  <a href="https://github.com/redcode9/Forkwing/releases/latest"><img src="https://img.shields.io/github/v/release/redcode9/Forkwing?logo=github&amp;label=release&amp;color=7164da" alt="GitHub release"></a>
  <a href="https://github.com/redcode9/Forkwing/actions/workflows/offline.yml?query=branch%3Amain"><img src="https://img.shields.io/github/actions/workflow/status/redcode9/Forkwing/offline.yml?branch=main&amp;label=tests&amp;logo=githubactions&amp;logoColor=white" alt="Tests on main"></a>
  <a href="https://nodejs.org/en/download"><img src="https://img.shields.io/badge/Node.js-20%2B-43853d?logo=nodedotjs&amp;logoColor=white" alt="The installer needs Node.js 20+"></a>
  <a href="https://github.com/redcode9/Forkwing/blob/main/docs/install.md"><img src="https://img.shields.io/badge/Python-3.9%2B-306998?logo=python&amp;logoColor=white" alt="The check command needs Python 3.9+"></a>
  <a href="https://buymeacoffee.com/redcode9"><img src="https://img.shields.io/badge/Buy%20Me%20a%20Coffee-ffdd00?logo=buymeacoffee&amp;logoColor=black" alt="Buy Me a Coffee"></a>
</p>

<h3 align="center">Give your coding agent the whole ticket list. Get one tested diff back.</h3>

```sh
npx forkwing@latest --agent claude-code
```

<p align="center">Also for <a href="#install">Codex, OpenCode and Pi</a></p>

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/11ae2236311b48a33bdaa2b7fd9f001679e0fcd85c127241da5114b3e6322829/docs/assets/tickets.svg" width="760" alt="Animation of six tickets in one repository. Five agents take them, and the two tickets that change orders.py go to the same agent. One command then repeats nine tests. One fails, because a regular user can download the export. The ticket goes back to its agent, all nine tests pass and one diff in five files remains."></p>

Forkwing is a skill, a set of instructions that your agent reads. It turns one session into a lead with a team. The lead gives each separate ticket to its own agent and keeps tickets that share a file together. Then one command repeats everyone's tests, adds old tests that use the changed files, and shows only the failures that your old code didn't have.

The edits in this replay are scripted. The tests and the diff are real, and you can [run them yourself](docs/assets/replay.md#six-tickets).

## Try it now

Install it in your project, start a fresh session and paste this.

```text
Use Forkwing for three small tasks.
Find three separate bugs or missing
tests in this repository and fix them.
Don't commit. Show me the diff, the
test results and anything you
couldn't verify.
```

Already have a list? Paste your tickets. In Claude Code you don't even have to name Forkwing. It [loaded by itself in 48 of 48 sessions](docs/activation-rate.md) with several tickets, unfinished work or a migration, and stayed out of all 48 with one small change or a question.

**Does a ticket leave something open?** If the answer changes access, data, cost or behavior, the skill tells the agent to build the rest and ask you. In a small test it [asked about 7 of 12 such decisions](docs/open-decisions.md), or 4 if you read the answers strictly.

**Dozens of other skills installed?** Type `/forkwing` once. Until then Claude Code [may hide what a new skill is for](docs/install.md#claude-code-with-many-other-skills). After that it loaded by itself in 47 of 48 sessions, even next to [293 other skills](docs/activation-rate.md#result-only-with-its-description).

**In Codex** start your request with `$forkwing`, also the one above. Since version 0.176.0 Codex tells the model [only the names of your skills](docs/install.md#codex-shows-only-names), so don't count on it to pick one by itself. In [four real sessions](docs/codex-check.md) with GPT-6.3 Astra and three tickets each, every agent reported back, the final check ran and hidden tests accepted all 12 tickets.

## Ten tickets, five minutes instead of eight

A ticket is one job on your list, such as a bug to fix. The lead is the agent you talk to. In this real session it gave ten tickets from Ansible to ten agents. **They did 13 minutes of work in 2:22**, because they worked at the same time.

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/e76b4a7e2c07240002733561ff24573db4eff1180eb5f8f26fd3277ca56ca35e/docs/assets/session.svg" width="760" alt="Animation of a real session on a time line. The lead reads ten tickets for 40 seconds. Then ten agents work side by side, each on one ticket, and finish 13:27 of work in 2:22. After that the lead repeats their tests. The whole session takes 5:10."></p>

The whole session took 5:10. The agent alone needed 8:05 for the same tickets and cost 30% less. It has less to do than ten agents together, because it reads the project only once. We knew these tickets from earlier tests, and this is one of the two middle sessions of six. In two of the six pairs the agent alone was faster. [All six sessions](docs/assets/replay.md#real-session)

## Ask for low cost, pay a third

A strong model is expensive, and most of a ticket list doesn't need one. So tell Forkwing to save money. **A small model then does every ticket, and your strong model only reads the changes and repairs what is wrong.**

```text
Use Forkwing for the tickets below.
Keep the cost of this work as low as
you can, but the results must not get
worse.
```

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/6ff61db2b21e6ab3ea722a496f64a2fdf7f8be222860784f11069ed194b2ff82/docs/assets/prices.svg" width="640" alt="Bar chart of the price of ten tickets, done twice. Opus alone cost $14.77 and solved 19 of 20. Opus alone, asked for low cost, cost $11.49 and solved 19. Forkwing, where Haiku works and Opus checks, cost $4.88 and solved 20. Forkwing with Haiku only cost $0.87 and solved 18. Haiku alone cost $0.88 and solved 17."></p>

In this test Claude Code did ten tickets from Ansible twice in each way. With Forkwing the bill was **67% lower than for Opus 5.6 alone** and 58% lower than for Opus with the same request to save. Reading the changes paid off. In one session Opus found that the small model's code could have reset every network interface by mistake, although its tests had passed. Forkwing took 48 minutes, Opus alone 51 and Opus with the request 40.

It is a small test. We knew the tickets from earlier tests, and ten tickets done twice prove no advantage. Haiku without Opus costs even less if you can live with a missed ticket now and then. [Read the test](docs/small-first.md)

## Two agents, one file, one lost fix

One ticket corrects the heading “Ordres”. Another adds a total. Both change `orders.py`. Give them to two agents that each work on a copy, and **the second save brings the typo back**.

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/11ae2236311b48a33bdaa2b7fd9f001679e0fcd85c127241da5114b3e6322829/docs/assets/same-file.svg" width="640" alt="Animation of the same page in two browser windows. On the left, two agents save their own copy of orders.py. The total 792 appears, but the heading is Ordres again and its test fails. On the right, one agent makes both edits. The heading is Orders, the total is there and all nine tests pass."></p>

Forkwing looks for shared files before anyone starts and gives both tickets to one agent. [Replay both versions](docs/assets/replay.md#same-file)

## The test passes. The cart is broken.

In this scripted replay, an agent changes how prices look and runs its own test. Green. But the cart adds up those prices, and **nobody ran the cart's old test**.

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/3ea24c3794c5f44ae20c384c6a6711cb68efe796fe9f253f9d597d2a1efb3e2a/docs/assets/old-test.svg" width="640" alt="Animation of a file map. An agent changes prices.py and test_prices.py passes. The cart uses prices.py too. The check command runs test_cart.py, which the agent did not run, and reports NEW FAIL with a TypeError. After cart.py is repaired nothing new fails."></p>

Forkwing's check finds old tests that use the changed files and runs them too. In 140 saved results on real tickets, agents had left ten broken test files that their last test command never ran. **The check named all ten, with no false alarm.**

That is no independent test, because those ten gave us the idea and come from two tickets. On 120 other results it named four of five. With three tickets the whole check usually takes about half a minute, and slow test suites can take two minutes. It runs up to 40 related files per project and lists the rest, together with end-to-end tests.

**Finding a broken test is not the same as repairing it.** We repeated six tickets that had gone wrong before, with Haiku 5.5 and 36 sessions for each way of working. **The agent alone left old tests broken in one session, Forkwing in three.** An agent that got one more sentence, to run the existing tests and repair what it broke, also failed once. So a free sentence did better than Forkwing here. [Read the test](docs/trap-tickets.md)

A likely reason is that Forkwing 1.8.9 skipped its own complete check in a third of those sessions. In a second test with 36 other tickets, **version 1.8.10 ran it in 36 of 36 sessions** and 1.8.9 in 30 of 36. That shows that the check runs, not yet that fewer tests break. [Read the second test](docs/final-check.md)

[See all numbers and limits](docs/result-quality.md#old-tests-that-no-agent-ran) · [Replay the cart](docs/assets/replay.md#old-test)

## Two tests are red. Did you break both?

An agent that sees red either repairs things that were broken last week or shrugs and says "not mine". **Forkwing's check asks the last commit.**

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/3ea24c3794c5f44ae20c384c6a6711cb68efe796fe9f253f9d597d2a1efb3e2a/docs/assets/already-red.svg" width="640" alt="Animation of a table with three tests. Two of them are red. The check command runs the red ones on the last commit too. test_tax failed there as well and is an OLD FAIL. test_signup passed there and is a NEW FAIL. After one fix the result says that nothing new fails."></p>

You get `NEW FAIL` for what this change broke and `OLD FAIL` for what was broken before. If the output doesn't tell, it says `UNKNOWN` instead of guessing. [Replay it](docs/assets/replay.md#two-red-tests)

Try it on your own changes, without any agent. Put your test command between the quotes. This is the path for Claude Code, [other agents use another folder](#install).

```sh
python3 .claude/skills/forkwing/scripts/check.py "python3 -m pytest -q"
```

## Would you merge this export?

The admin gets the file. A regular user sees no download button. It looks finished, until **a regular user types the address**.

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/11ae2236311b48a33bdaa2b7fd9f001679e0fcd85c127241da5114b3e6322829/docs/assets/refused.svg" width="640" alt="Animation with two browser windows. The admin sees a Download button and gets two orders. The regular user sees no button, opens /orders.csv directly and gets 200 OK with the same two orders. After the fix, the same request returns 403 Forbidden."></p>

When a change touches access, money or stored data, the skill tells the agent to test what must be refused too.

[▶ Watch the same check as a video, 19 seconds](https://github.com/redcode9/Forkwing/blob/8a4818a5b6c8ac5b60f544d89809b26d844f9e8429a785947a118e013600918e/docs/assets/direct-request.mp4) · [Read the patch and its tests](bench/demo/README.md#inspect-a-local-review-packet)

<details>
<summary>Catch three wrong changes on your machine, without a model</summary>

You need Git and Python 3.11+.

```sh
git clone https://github.com/redcode9/Forkwing
cd Forkwing
python3.11 -m bench.demo.review
```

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

We wrote these five changes, three of them wrong on purpose. The review adds [four outside checks](bench/demo/check.py) and compares the changed files with the task. [Read the code](bench/demo/review.py)

</details>

## The ideas behind it

Nothing here is magic. Forkwing puts four old ideas into words that a coding agent follows.

| Idea | In plain words | What Forkwing does |
|---|---|---|
| **Side by side** | Ten cooks are faster than one, until they all wait for the same oven. [Amdahl described the limit in 1967](https://doi.org/10.1145/1465482.1465560). | One agent per separate ticket, and a short final check, because everybody waits for that one |
| **Shared things stay together** | Two people can't fill in the same form at the same time. [In nine open-source projects such conflicts were frequent](https://homes.cs.washington.edu/~mernst/pubs/vc-conflicts-tse2013-abstract.html). | Tickets that change the same file go to the same agent |
| **Test what the change can reach** | If you replace a pipe, you check every tap behind it, not the whole city. [Researchers call it test selection](https://doi.org/10.1145/2771783.2771784). | The check finds old tests that use the changed files |
| **Compare before and after** | Was the lamp already broken when you moved in? Look at the photo from the first day. | The check repeats failing tests on your last commit |

We collected [87 papers and algorithms](docs/papers.md), most of them read only as a summary, and we test an idea before it ships. Several didn't make it, and that page says why.

## 65 real tickets, three ways

We gave Claude Code with Sonnet 5.6 real tickets from Ansible, Open Library and qutebrowser, three to ten at a time. Hidden tests scored the results. All three ways solved the same number, 64 of 65. **Forkwing took the least total time in all three checks.**

<p align="center"><img src="https://raw.githubusercontent.com/redcode9/Forkwing/bab7117d0e844dc1806d2da16642fdcbd6bfd622ceb113e51b690758bcd70988/docs/assets/minutes.svg" width="640" alt="Bar chart of the time in three checks. For 40 new tickets, ten at a time, Forkwing took 36 minutes, the agent alone 38 and Superpowers 7.1.0 70. For 12 new tickets, each done twice, 35, 41 and 46. For 13 tickets from Ansible, most of them known to us, 9, 21 and 26. In each check all three solved the same number of tickets."></p>

Before you believe a chart from the people who made the tool, read this. The checks ran on 1.8.0, on 1.8.1 and on a build after 1.8.2.

- **Against Superpowers** Forkwing needed about half the time on the 40 tickets. One long session of Superpowers makes up most of that gap.
- **Against the agent alone** we claim no win. We had asked for 25% less time on new tickets and got 14% and 6%. We called Forkwing by name in the two smaller checks.
- **It costs more.** The 40 tickets came to $11.74, against $8.70 for the agent alone and $8.90 for Superpowers. Forkwing used a third fewer tokens, but it wrote almost twice as much text as the agent alone.
- **Solved is not the same as clean.** On the 40 tickets Forkwing and Superpowers each left 38 without broken tests, the agent alone 39.
- **It is getting faster.** On 30 known tickets, each done twice, version 1.8.6 took 41 minutes and 1.8.4 took 53. The agent alone took 92 there but won two of six pairs, so that isn't a win by our rules either.

Every session is public. [40 tickets](docs/backlog-check.md#fourth-result-faster-than-superpowers-by-our-rule-level-with-the-agent-alone) · [12 tickets](docs/shared-check-2.md#result-every-ticket-solved-by-all-forkwing-fastest-in-total-but-no-win-by-our-rule) · [13 tickets](docs/shared-check.md) · [30 known tickets](docs/papers.md#result-faster-than-184-not-proven-against-the-agent-alone)

<details>
<summary>Compare all seven workflows on ten tickets per session</summary>

Two sessions for each workflow, 20 tickets in total, with the smaller Haiku 5.5 and Forkwing 1.8.0. Forkwing was [level with Superpowers](docs/backlog-check.md#third-result-much-faster-than-170-level-with-superpowers) here and slower than the agent alone.

| Workflow | Solved | Left clean | Minutes | Tokens | Cost |
|---|---:|---:|---:|---:|---:|
| Agent alone | 20 | 15 | 9 | 18.5M | $0.61 |
| Superpowers 7.1.0 | 20 | 19 | 11 | 20.1M | $0.65 |
| agent-skills 0.6.21 | 19 | 18 | 11 | 28.9M | $1.05 |
| **Forkwing 1.8.0** | **20** | **18** | **12** | **20.1M** | **$0.61** |
| compound-engineering 3.41.0 | 19 | 19 | 23 | 19.4M | $3.21 |
| Forkwing 1.7.0 | 20 | 19 | 38 | 38.1M | $4.13 |
| mattpocock/skills 1.3.2 | 19 | 19 | 54 | 49.6M | $2.61 |

"Left clean" counts the tickets whose touched tests pass on the code as the agent left it. One session of Forkwing 1.7.0 and one of compound-engineering also used Sonnet 5.6, which raised their cost. We called Forkwing by name, while Superpowers and agent-skills had to start by themselves. Two sessions are too few to rank anyone.

We have not compared Oh My OpenAgent with a paid model. [What we must show before we claim more](docs/comparison.md)

</details>

## Install

Run one line in your project. You need Node.js 20+.

- **Claude Code** · `npx forkwing@latest --agent claude-code`
- **Codex** · `npx forkwing@latest`
- **OpenCode** · `npx forkwing@latest --agent opencode`
- **Pi** · `npx forkwing@latest`, then trust the project. Pi has no built-in agents, so the tasks run one after the other.

You get one folder with 15 text files and two scripts: one runs your tests, the other shows the agent the finished page. Global settings stay as they are, and the installer never overwrites an existing copy. Agents start only if your host supports them and you allow it, at most ten at once.

<details>
<summary>Where is it, and does my agent see it?</summary>

In a fresh session, ask your agent to list its project skills. If `forkwing` is missing, look for this file.

- **Claude Code** · `.claude/skills/forkwing/SKILL.md`
- **Codex** · `.agents/skills/forkwing/SKILL.md`
- **OpenCode** · `.opencode/skills/forkwing/SKILL.md`
- **Pi** · `.agents/skills/forkwing/SKILL.md`, the same folder as Codex

Hermes loads Forkwing since 1.8.1, from the Codex folder after `hermes skills trust`, and runs its tickets side by side. We checked that with a scripted model only.

[What we tested on each host](docs/compatibility.md)

</details>

[Upgrade or remove](docs/install.md#upgrade-or-remove) · [Install offline](docs/install.md#offline-or-git-installation) · [Troubleshooting](docs/install.md#check-the-installation)

## Only one small task?

Then you don't need a team, and the skill says so. It tells your agent to make the change, test it and stop. In [20 single tasks](docs/real-bugs.md#third-set-swe-bench-pro), Sonnet 5.6 solved all of them without any workflow.

It can't rescue a very small model either. Qwen3 4B changed nothing on its own when we asked for the export. With Forkwing it broke the file. [▶ Watch it go wrong, 68 seconds](https://github.com/redcode9/Forkwing/blob/4f7065fbad5f406540f3c1c18d0634d8d62a90d12bbb6ad224f5c8eb810da13c/docs/assets/local-pair.mp4) · [Read the records](docs/local-pair.md)

## Go further

- [Read the whole skill](skills/forkwing/SKILL.md), it is short
- [Resume interrupted work](skills/forkwing/references/recovery.md)
- [Move from Superpowers or Oh My OpenAgent](skills/forkwing/references/migration.md), with a preview and an undo
- [Use local models](skills/forkwing/references/local-models.md)
- [Add the optional Python helpers](docs/install.md#optional-helpers)

[All documents](docs/README.md) · [Measurements](docs/experiments.md) · [Comparison protocol](docs/comparison.md) · [Roadmap](docs/roadmap.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Attribution](NOTICE) · [Buy me a coffee](https://buymeacoffee.com/redcode9)
