# Forkwing documentation

Start with the [project page](../README.md). This list has everything else, sorted by what you want to know.

## Use it

- [Install, upgrade or remove](install.md)
- [How it works](how-it-works.md), in one picture
- [What we tested on each host](compatibility.md)
- [Does it work in Codex with a real model?](tests/codex-check.md) In 4 of 4 sessions
- [Does an agent ask, or does it guess?](tests/open-decisions.md) It names its choices, and one sentence makes it ask
- [Resume a reviewed change](journal.md), [recover an integration](recovery.md) and [disposable workspaces](workspaces.md), all with the optional helpers

## Does it work?

- **[What the next version must show](next-release.md)**, written before the results
- [The same five tasks on four hosts](tests/every-agent.md) Rules, free checks and commands for each model
- [One wish, four ways](tests/showcase.md), with films. Start here
- [Public tickets, five ways of working](tests/public-check.md) Asked to keep costs low, Forkwing solved 20 known tickets for $2.08. Claude Code alone solved 19 for $5.52. Without that request Forkwing cost 9% more. The original test missed its speed and price goals.
- [Two tickets, one file, a clean merge and a broken result](tests/same-file.md) Separate agents and a merge by Git got 3 of 8 lists right. Forkwing, Claude Code alone and Ultracode got all 8
- [How much does the price test move by itself?](tests/repeat.md) Three runs each: Forkwing at low cost $2.35 with 19 solved on average, Claude Code alone $5.29 with 19.7
- [Forkwing and Ultracode on twenty tickets](tests/ultracode.md). The sessions are running
- [Short lists of small tasks](tests/small-lists.md) Our agents made them dearer. The second correction starts none for small tasks and costs 14% more than Claude Code alone, instead of 96%
- [Finding the file for a small local model](tests/find-the-file.md) and [reminding it more often](tests/three-notes.md) The search helped a little, the reminders did not
- [One session, ten tickets](tests/backlog-check.md), against the agent alone and other workflows
- Several tickets in one repository, [first check](tests/shared-check.md) and [second check](tests/shared-check-2.md)
- [What will the next developer have to change?](tests/maintainability.md) Saved patches, test strength and rules for blind review
- [How good are the results, beyond the hidden tests?](tests/result-quality.md)
- [Does it load when you do not name it?](tests/activation-rate.md)
- [Does it leave fewer broken tests behind?](tests/broken-results.md)
- [Which changes did the check catch?](tests/check-patches.md) The shipped checker caught 20 of 30 with no false alarms. The experimental checker failed the last Ansible replay. Only 2 of 7 clean changes met the rule. We required 5.
- [Does it help an agent to repair what it breaks?](tests/trap-tickets.md) Not in this test
- [Does the lead run the complete check?](tests/final-check.md) Since 1.8.10 in 36 of 36 sessions
- [Which model should start?](tests/model-choice.md) The table behind the optional model comparison
- [Can a small model do every ticket first?](tests/small-first.md) Same quality as Opus alone for a third of the price, on ten known tickets
- [Look at the result before you say it is done](tests/look.md) One command shows the agent what the user will see. The first version failed its test, the second one passed
- [Think like the user before a new program](tests/new-programs.md) Twelve new wishes, 17 of 24 times the favourite. Two earlier versions failed their tests
- [Does the program do all that the person meant?](tests/whole-wish.md) 17 faults instead of 29 in twelve new programs, and 15 of 24 times the favourite
- [The same five programs again](tests/five-again.md) Fastest and cheapest, but not the favourite
- [The same tests for every version](tests/scenarios.md) Eighty-three everyday wishes that never change
- [Real bugs, one at a time](tests/real-bugs.md)
- [Interrupted work](tests/interrupt-check.md)
- [Replay the animations](assets/replay.md)

## What we tried and learned

- [Papers behind Forkwing](papers.md) and what each one changed
- [Does typed text stay?](tests/keep-typing.md) Faults went from 36 to 22 at the same speed, but testers liked the older programs a little more. The next try, with new wishes, [passed](tests/whole-wish.md)
- [Does every button work?](tests/every-button.md) A list of unpressed buttons cost time and did not lead to fewer faults. A third of all faults was one mistake
- [Does an agent believe a wrong reason?](tests/false-reasons.md) Hardly: Claude Code alone saw through 11 of 12, so we added nothing
- [Can cheap agents do the tickets for a strong lead?](tests/small-agents.md) It saved money, but less than we asked for while the lead kept the hard ones
- [Do agents write less if they use the edit tool?](tests/edit-tool.md)
- [Does a second reader find misread tickets?](tests/second-reader.md)
- [When some tasks share code](tests/share-groups.md)
- [Workflows compared with Forkwing](tests/workflows-compared.md)
- [Why Markdown and Python, and not Rust?](language.md)

## Small and local models

- [Does the relay help a local model?](tests/local-relay.md) Not shown yet. One model solved 19 of 40 runs with it and 17 without, and four runs with it broke working code
- [A small model on a normal laptop](tests/local-hardware.md) It solves small tasks only. Neither Superpowers nor our own plugin helped, so we left the plugin out
- [What happened when we asked a local model to edit orders.py?](tests/local-pair.md)
- [Does a file hint help a local coding agent?](tests/checked-edits.md)
- [Local pilot with 120 runs](tests/local-pilot.md), [catalog observations](older/local-probe.md) and [model selection](older/local-routing.md)

## Project

- [What comes next](roadmap.md)
- [Release log](older/release-log.md) with the [checksums of each release](older/experiments.md#distribution-1101)
- [Architecture and trust boundaries](architecture.md)

## Older studies and protocols

These describe earlier versions or the test programs.

- [Evidence and decisions](older/research.md), [benchmark protocol](older/benchmarks.md) and [comparison plan](older/comparison.md)
- [Activation controls](older/activation-controls.md) and [activation preflight](older/activation.md)
- [Instruction detail](older/calibration.md), [context exchange](older/context-study.md), [queue study](older/queue-study.md) and [size of a fair comparison](older/power-screen.md)
- [Two workers](older/two-workers.md), [checkpoints](older/checkpoints.md), [local lab](older/lab.md), [offline runs](older/ledger.md) and [session evidence](older/session.md)
- [Local results](older/results.md) and [local validation](older/validation.md)
