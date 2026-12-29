# Forkwing documentation

Start with the [project page](../README.md). This list has everything else, sorted by what you want to know.

## Use it

- [Install, upgrade or remove](install.md)
- [How it works](how-it-works.md), in one picture
- [What we tested on each host](compatibility.md)
- [Does it work in Codex with a real model?](codex-check.md) In 4 of 4 sessions
- [Does an agent ask, or does it guess?](open-decisions.md) It names its choices, and one sentence makes it ask
- [Resume a reviewed change](journal.md), [recover an integration](recovery.md) and [disposable workspaces](workspaces.md), all with the optional helpers

## Does it work?

- [One wish, four ways](showcase.md), with films. Start here
- [One session, ten tickets](backlog-check.md), against the agent alone and other workflows
- Several tickets in one repository, [first check](shared-check.md) and [second check](shared-check-2.md)
- [How good are the results, beyond the hidden tests?](result-quality.md)
- [Does it load when you do not name it?](activation-rate.md)
- [Does it leave fewer broken tests behind?](broken-results.md)
- [Does it help an agent to repair what it breaks?](trap-tickets.md) Not in this test
- [Does the lead run the complete check?](final-check.md) Since 1.8.10 in 36 of 36 sessions
- [Can a small model do every ticket first?](small-first.md) Same quality as Opus alone for a third of the price, on ten known tickets
- [Look at the result before you say it is done](look.md) One command shows the agent what the user will see. The first version failed its test, the second one passed
- [Think like the user before a new program](new-programs.md) Twelve new wishes, 17 of 24 times the favourite. Two earlier versions failed their tests
- [The same five programs again](five-again.md) Fastest and cheapest, but not the favourite
- [The same tests for every version](scenarios.md) Eighty-three everyday wishes that never change
- [Real bugs, one at a time](real-bugs.md)
- [Interrupted work](interrupt-check.md)
- [Replay the animations](assets/replay.md)

## What we tried and learned

- [Papers behind Forkwing](papers.md) and what each one changed
- [Does typed text stay?](keep-typing.md) Faults went from 36 to 22 at the same speed, but testers liked the older programs a little more. Next try with new wishes
- [Does every button work?](every-button.md) A list of unpressed buttons cost time and did not lead to fewer faults. A third of all faults was one mistake
- [Does an agent believe a wrong reason?](false-reasons.md) Hardly: Claude Code alone saw through 11 of 12, so we added nothing
- [Can cheap agents do the tickets for a strong lead?](small-agents.md) It saved money, but less than we asked for while the lead kept the hard ones
- [Do agents write less if they use the edit tool?](edit-tool.md)
- [Does a second reader find misread tickets?](second-reader.md)
- [When some tasks share code](share-groups.md)
- [Workflows compared with Forkwing](workflows-compared.md)
- [Why Markdown and Python, and not Rust?](language.md)

## Small and local models

- [What happened when we asked a local model to edit orders.py?](local-pair.md)
- [Does a file hint help a local coding agent?](checked-edits.md)
- [Local pilot with 120 runs](local-pilot.md), [catalog observations](local-probe.md) and [model selection](local-routing.md)

## Project

- [Roadmap and release log](roadmap.md), [backlog](backlog.md) and [goal](goal.md)
- [Experiment log](experiments.md) and [checksums of each release](experiments.md#distribution-1101)
- [Architecture and trust boundaries](architecture.md)

## Older studies and protocols

These describe earlier versions or the test programs.

- [Evidence and decisions](research.md), [benchmark protocol](benchmarks.md) and [comparison plan](comparison.md)
- [Activation controls](activation-controls.md) and [activation preflight](activation.md)
- [Instruction detail](calibration.md), [context exchange](context-study.md), [queue study](queue-study.md) and [size of a fair comparison](power-screen.md)
- [Two workers](two-workers.md), [checkpoints](checkpoints.md), [local lab](lab.md), [offline runs](ledger.md) and [session evidence](session.md)
- [Local results](results.md) and [local validation](validation.md)
