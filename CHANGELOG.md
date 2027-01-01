# Changelog

## v1.12.2 · 2026-12-31

**Fewer agents, lower cost.** Your agent now does small tasks itself, one after the other, however many there are. Only long tasks are shared out, and a cheaper model starts them without being asked. If one change affects another, a test has to check both together. The lead still reads all changed logic, because that is where it found the mistakes that the tests had missed.

**Two tasks in the same file.** A reader asked whether a clean merge can still break the program. It can. With one agent per task and a merge by Git, only 3 of 8 small lists ended right. Forkwing got all 8 right, and so did Claude Code alone for less than half the price. [Results](docs/results.md#two-tasks-in-the-same-file)

**A small repository.** It now holds only what you install, its tests and three guides. All results are on [one page](docs/results.md). The test programs, raw data and older documents moved to the [`lab` branch](https://github.com/redcode9/Forkwing/tree/lab). The programs that you install work as before.

## v1.12.1 · 2026-12-31

**A project page for everybody.** It now says in plain words what Forkwing lets you do, shows three examples, compares the results and tells you when you don’t need it. The first animation gives every agent a lane. You see the tasks, the work, the test that fails and the repair. Technical details moved to the [documentation](https://github.com/redcode9/Forkwing/blob/lab/docs/README.md). The skill and its programs are the same as in 1.12.0.

## v1.12.0 · 2026-12-31

**We kept the existing checker.** The new checker [failed the last Ansible replay](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/check-patches.md#last-linux-replay). It cleared only 2 of 7 clean changes. We required 5. The new checker and a copy of the old one without its 40-file limit each caught 6 of 7 broken changes and raised no alarms. The shipped checker caught 20 of 30 broken [shop changes](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/check-patches.md) with no false alarms on 30 clean ones.

**Install and remove.** The [installer](docs/install.md) tells you how to start in Claude Code, Codex, OpenCode or Pi. Add `--no-gate` to skip the reminder in Claude Code. In Codex, `--hint` adds one line to `AGENTS.md`. Run `npx forkwing --remove` with the same agent option to remove unchanged files. Your edits stay.

**The browser keeps its sandbox.** If the browser fails to start, Forkwing no longer tries again without the sandbox. It keeps existing pictures and accepts confirmation prompts only with `--test-data`.

**More time for a slow first start.** The first browser now has 45 seconds to start instead of 15.

**How we assign tasks.** Workers use your session's model unless you ask for low cost. Then a small model starts every task. The lead takes over after two failed repairs and fixes new failures in the combined check. With the earlier formula, the first run solved 20 for $5.68 and the rerun solved 19 for $1.77.

**Half the price of Claude Code alone on [20 known Ansible tickets](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/public-check.md).** With the low-cost request, Forkwing solved 20 for $2.08. The ticket tests found no new failures. Haiku started each ticket and Sonnet checked the changes. Claude Code alone solved 19 for $5.52. We ran each list once per configuration.

**Try a local model (experimental).** Start a model that can use tools. Run `npx forkwing --local pi` or [replace `pi`](docs/install.md#run-with-a-local-model) with `opencode` (OpenCode 1 or 2), `claude` or `codex`. The relay supplies a file list, excerpts from files you name and any test command it finds. It asks the server to limit thinking, retries a looping reply once and can remind the agent once about a missing edit or test. The relay uses only local connections and leaves your settings unchanged. Servers, plugins and commands can still go online.

The relay is experimental and we have not shown that it helps. On [known development tasks](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/local-relay.md) Ornith solved 19 of 40 with the relay and 17 alone, but four relay sessions broke working code and none did without it. On the 16 pairs solved both ways the median time ratio was 23% lower. Qwen4 solved 15 of 15 both ways with an earlier relay, and overall the time hardly changed.

**We left out the [second reader](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/second-reader.md#can-the-reader-show-a-failure).** It found at most one of nine faulty results and raised 26 false alarms on 94 good ones.

## v1.11.0 · 2026-12-29

**Programs with fewer faults.** Before it builds, your agent now looks at your wish once more as your adviser and asks where its plan gives you less than you expect. Its browser check notices typed text that gets lost and shows printed pages as they come out of the printer. In [our test](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/whole-wish.md) twelve new programs had 17 faults instead of 29, and AI testers who did not know which was which preferred them 15 of 24 times.

**It stops at an unfinished list.** When several agents shared your list, a small script in Claude Code now stops the lead if it wants to finish before all changes were tested together, if code changed after that test or if the test failed. It does so once and says what is missing. [How it works](docs/how-it-works.md)

**Free and open source.** Forkwing now has the [Apache License 2.0](LICENSE). You may use, change and share it, also at work.

**Low cost with Sonnet on a rerun.** The formula chose who started by price, time and past results in the project. Its first run on [twenty public tickets](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/public-check.md) solved all 20 for $5.68. After a correction, Haiku worked and Sonnet checked for $1.77. Claude Code with Sonnet alone cost $5.52. Both solved 19.

**Compared in public, also where we do not win.** Without the wish for low cost, Forkwing was neither better nor clearly faster than Claude Code alone, Superpowers and mattpocock/skills on these tickets, and it cost 9% more than Claude Code alone.

**Not in it: a plugin for local models.** We built one and tested it on a Mac with 16 GB. It was worse than OpenCode alone, so we left it out. [What happened](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/local-hardware.md)

**Easier to read.** The documentation is sorted into guides and test results, and you can report a security problem in private.

## v1.10.1 · 2026-12-28

**A project page to watch.** Animations, films of real programs and moving charts now show what Forkwing does. The page has 546 words instead of 891. The full tables, with everything that went wrong, are in the [test pages](https://github.com/redcode9/Forkwing/blob/lab/docs/README.md). The instructions for your agent are the same as in 1.10.0.

## v1.10.0 · 2026-12-28

**Programs that people like better.** When you ask for a new program, your agent now thinks first about who will use it, what they will bring and what they would miss after a week. It builds the best of it. Then it tries what clumsy users do: press twice, type nonsense, change something that is already in use. In [our test](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/new-programs.md) twelve wishes, from a gradebook to a music player, were built with and without Forkwing. AI testers who did not know which was which made Forkwing's program their favourite in 17 of 24 judgements. It took 21% less time and cost 14% less than Claude Code alone. The checks were nearly level, with 328 and 326 of 336. Two earlier versions of this change did not pass, and we publish them too.

**Fewer failed visits.** When your agent looks at the page it built, it now waits until the page is ready, can choose from lists, and stops if another project's program answers at the same address.

**The same scenarios every time.** [Forty-seven everyday wishes](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/scenarios.md) are fixed now, so that every later version can be compared with the same ones.

## v1.9.0 · 2026-12-27

**Forkwing looks at what it built.** When you ask for a page, an app or a game, your agent now opens it at the size of a computer and of a phone, clicks through it like you would, looks at the pictures and repairs what is wrong. This works on macOS and Linux with Python 3.9 or newer and Chrome or a similar browser. Nothing else is installed. Without a browser, your agent says that nobody has seen the result.

**Fewer refused commands.** Your agent now writes its commands so that Claude Code can approve them more easily. On six new programs 2 commands were refused instead of 11.

**Better results in our test.** Six people's wishes, from an office booking page to a diary for medicines, were each built with and without these two changes. AI testers who did not know which was which preferred the new results in 20 of 24 comparisons. The work took 20% less time and cost 14% less, and two of the six programs saved all of the time. An earlier attempt had failed the same kind of test. Afterwards we shortened the instructions and compared them with the longer ones on six more programs. This release contains the shorter ones, so the numbers above come from the longer ones. The shorter ones failed their first test, because the agent could not open its page in two programs. After a repair testers preferred them in 8 of 12 comparisons, but they took 6% more time, cost 10% more and had 5 commands refused instead of 2. [All tests, with faults and limits](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/look.md)

**See it for yourself.** Watch four agents build [the same five programs](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/showcase.md): a game, a shop program, a restaurant website, a money app and a Mac cleaner. Forkwing was the fastest and cheapest over all five, and Claude Code alone made the tester's favourite more often. We made these films before Forkwing could look at its results.

## v1.8.11 · 2026-12-27

**Ask for low cost and pay a third.** If you tell Forkwing to keep the cost low, a small model now does every ticket that it shares out, and your strong model reads the changes and repairs what is wrong. In a [paid test with fixed rules](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/small-first.md) Haiku 5.5 worked and Opus 5.6 checked. This solved 20 of 20 tickets for $4.88. Opus alone solved 19 for $14.77, and 19 for $11.49 with the same request. These are ten known tickets from one project, done twice, so it is no proof yet. We tested it in Claude Code only. Nothing changes if you do not ask for low cost.

**It asks about open decisions.** If a ticket leaves out something that changes access, data, cost or behavior, the skill now tells the agent to build the rest and ask. In a [paid test](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/open-decisions.md) with Sonnet 5.6 it asked about 7 of 12 such decisions, or 4 if you read the answers strictly, and 1.8.10 about none. One sentence in your request does the same.

- **Codex works with a real model.** In [four sessions](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/codex-check.md) with GPT-6.3 Astra every agent reported back, the final check ran and hidden tests accepted all 12 tickets. For more tickets than places, the skill now tells the lead to start the next agent when one reports. We have not tested that yet.
- If a path is missing in the current folder but exists in the main folder of the repository, the check now says so.
- We also publish a [test that did not reach its goal](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/small-agents.md). Cheap agents for the clear tickets only saved 20%, and we had asked for 25%.

## v1.8.10 · 2026-12-26

**The complete check now runs.** After all agents report, the lead must repeat their tests together with old tests that use the changed code. In an earlier test 1.8.9 skipped this step in 12 of 36 sessions. The skill now makes it the next call after the reports, and every agent reminds the lead. In a [paid test with fixed rules](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/final-check.md) the lead ran it in 36 of 36 sessions, and in 30 of 36 with 1.8.9. This shows that the check runs, not that fewer tests break.

**Fewer false "nothing new fails".** If no known test command ran the old tests that use the changed code, the result now says so and asks for one.

- A quick try after the tests no longer hides them. The check keeps the last test that passed for each task.
- Each project in a repository gets its own share of up to 40 related test files. Before, all projects shared 40. In the paid test half of the complete checks took more than 26 seconds, with 1.8.9 more than 16.
- We also publish a [test that Forkwing did not win](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/trap-tickets.md). On six tickets that had gone wrong before, 1.8.9 left old tests broken in 3 of 36 sessions, the agent alone in 1.

## v1.8.9 · 2026-12-25

**Advice for Codex.** Since version 0.176.0 Codex tells the model only the names of your skills and not what they are for. So start your request with `$forkwing`. The installer, the README and the [guide](docs/install.md#codex-shows-only-names) now say so, and the guide names the setting that brings the descriptions back.

**A README that shows more.** The paper birds in the banner now fly. A new animation shows how the check tells an old failure from a new one, replayed with the real command, and another plays the recorded times of a real session with ten agents. A new section explains the ideas behind Forkwing in plain words. The chart shows all 65 tickets of our three checks instead of 25, and the text next to it says what the numbers do not prove.

**A tidier repository.** The documents have an [index](https://github.com/redcode9/Forkwing/blob/lab/docs/README.md), and five images that no page used are gone.

## v1.8.8 · 2026-12-25

**Advice for Claude Code with many skills.** Claude Code hides the descriptions of rarely used skills if you have many. A fresh Forkwing is then only a name in a long list. In a [paid test](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/activation-rate.md#result-only-with-its-description) with 293 other skills it loaded by itself in 1 of 48 sessions that way, and in 47 of 48 with its description. Type `/forkwing` once to bring its description back, and again if it stops loading by itself. The installer and the [guide](docs/install.md#claude-code-with-many-other-skills) now say so.

**Clearer advice for unclear answers.** If the output hides the error of a failing test, the check cannot compare it with the old code and says UNKNOWN. It now also says how to repeat the command so that the error is shown. Errors that contain a temporary path are no longer cut off at different places in the two runs.

## v1.8.7 · 2026-12-25

**A faster search in big repositories.** The search for related tests asked Git for hundreds of names one after the other. It now asks for all of them at once and finds the same tests in the same order. In a rebuilt session with ten Ansible projects one check took 107 seconds instead of 229.

- Stopping the check while it cleans up no longer leaves a copy of the project in the temporary folder. If the cleanup hangs, another stop ends it.
- The search also works if your Git settings always print colors. Before, it then found no related tests and did not say so.
- We dropped a faster idea. After a clean check, the next one looked only at later changes and took 12 seconds, but [a review](https://github.com/redcode9/Forkwing/blob/lab/docs/papers.md#a-shortcut-that-we-dropped) found four cases where it missed a broken test.

## v1.8.6 · 2026-12-25

**A shorter final check.** With ten Ansible projects in one repository it took 29 to 52 seconds instead of 48 to 89, with the same answers. It now writes the copy of the old code while it searches for related tests, searches several projects at once and deletes the copy in parallel.

- Whole sessions got faster too. On 30 known tickets, each done twice, it took 41 minutes and 1.8.4 took 53, for the same cost. Both solved 58 of 60, and the new version left 59 clean instead of 60. The agent alone took 92 minutes, but it was faster in two of six pairs. We had asked for five wins, so [we do not claim to be faster than the agent alone](https://github.com/redcode9/Forkwing/blob/lab/docs/papers.md#result-faster-than-184-not-proven-against-the-agent-alone). Forkwing cost 42% more.
- New page: [78 papers and algorithms](https://github.com/redcode9/Forkwing/blob/lab/docs/papers.md) and what we do with them.

## v1.8.5 · 2026-12-25

**No more long waits for one test.** To learn whether a failing test is older than its change, an agent asked the check to compare that test. The check then also looked for every other test that uses a changed file, from all agents. With ten Ansible projects in one repository this took up to ten minutes.

- New option `--alone`: compare only the given test. Agents now use it for this question. The final check of the lead still runs the related tests. In three rebuilt cases, each measured once, the answer came after 3, 22 and 47 seconds instead of 155, 103 and 605.
- The search for related tests takes about half the time in these cases and chooses the same tests.
- We found this in a [paid test](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/edit-tool.md#result-of-the-second-test) of another change. That change made the sessions slower and is not in the skill.

## v1.8.4 · 2026-12-24

**A corrected explanation. The skill is the same as in 1.8.3.** The README said that Forkwing cost more than the agent alone because ten agents each start from zero. That is the smaller part. About 70% of the difference is text: the agents write almost twice as much for changes of the same size.

- We tried one sentence that keeps the agents from editing files with shell scripts. On 40 new tickets it solved as many and lowered the cost by 6%. We had asked for 10% before the runs, so [it is not in the skill](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/edit-tool.md).

If you have 1.8.3, you do not need to upgrade.

## v1.8.3 · 2026-12-24

**Clear answers for Qt projects.** Some tests failed before your change because of a Qt warning. The check now recognizes them as old failures. Before, it answered UNKNOWN.

- The check compares all Qt messages of such a test. If one changed, or the report does not show them all, or two failing tests have the same name, the answer stays UNKNOWN. In two test sessions on qutebrowser the old check gave no answer for 11 of 20 tickets for this reason.
- The Hermes guide says how to start workers and wait for them. A single query allows two workers in total, and a call with more starts none. [Checked with a scripted model](https://github.com/redcode9/Forkwing/blob/lab/docs/compatibility.md#hermes-workers).

**What we measured.**

- In Claude Code the skill [loaded by itself in 48 of 48 sessions](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/activation-rate.md) where it should and in none of 48 where it should not.
- On 40 new tickets the agent alone, Forkwing and Superpowers each solved 39. Forkwing took 6% less time than the agent alone and about half the time of Superpowers, and it cost the most. [One long session decides the second number](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/backlog-check.md#fourth-result-faster-than-superpowers-by-our-rule-level-with-the-agent-alone). These sessions ran before the change to the check.

Back up the installed skill before upgrading and restore the backup to roll back. No data migration is needed.

## v1.8.2 · 2026-12-24

**A faster check on slow projects.** On two saved qutebrowser projects the check took 34 to 58 seconds instead of 180 to 191. [How we measured it](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/result-quality.md#old-tests-that-no-agent-ran).

- The check no longer adds end-to-end tests and benchmarks on its own. It names those that use the changed files. In 1.8.1 one of them could delay the check by minutes and end it with UNKNOWN.
- Related old tests run in small groups, the most likely to break first, and stop after one minute instead of two. A slow file usually costs only its own group now. The check names the files that did not finish in time.

On the 260 saved results from before, the check names the same broken test files as 1.8.1. We have not repeated the paid comparison with this version.

Back up the installed skill before upgrading and restore the backup to roll back. No data migration is needed.

## v1.8.1 · 2026-12-24

**Old tests that nobody ran.** An agent can pass its own test and still break an old one elsewhere. The check now looks for such tests.

- `check.py` now also runs old tests that use the files you changed, when no agent ran them. It names the ones that newly fail and lists related tests that it did not run. On 140 saved results it named all ten broken test files that the agents had missed, without a false alarm. The ten come from two tickets, and the idea came from those same results. [See the limits](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/result-quality.md#old-tests-that-no-agent-ran).
- Tests that read the Git state are now compared fairly. The copy of the old code has its own small repository.
- Hermes loads the skill again. It had blocked 1.8.0 because of two example lines in a guide.
- The README is new, with animations that you can replay.

We [compared this skill](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/shared-check-2.md) with the agent alone and with Superpowers on 12 tickets that no earlier run had used, twice each. All three solved every ticket and broke no old test. Forkwing took 35 minutes, the agent alone 41 and Superpowers 46. That is below the margin that we had set for a win, and Forkwing cost the most. We make no claim that Forkwing beats Superpowers.

Back up the installed skill before upgrading and restore the backup to roll back. No data migration is needed.

## v1.8.0 · 2026-12-23

**Several tasks at once.** Hand over a list of tickets. The skill starts one agent per separate task, gives tasks that share a file to one agent, and checks everything with one command.

- The new script `check.py` runs your test commands now and, for those that fail, on the last commit. It names the failures that are new and those your old code already had. When it cannot tell, it says UNKNOWN. The npm installer adds it. It needs Python 3.9 or newer on Linux or macOS.
- With `check.py --task` each agent leaves its test command behind, and `check.py --all` repeats all of them side by side.
- In Claude Code, agents start in the foreground. Their reports arrive together and they can get permission to run tests.
- The rules for the agents are in one file, `references/worker.md`, so a model cannot shorten them on the way.
- For work that outlasts a session, the skill asks for one short note and checks it against the code before it goes on.
- The guides for planning and verification are much shorter. `references/delegation.md` is gone. Its rules are in `SKILL.md` and `references/worker.md`.

We [measured this version](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/backlog-check.md#third-result-much-faster-than-170-level-with-superpowers) on two groups of ten tickets that no earlier run had used. It solved 20 of 20, like 1.7.0, in 67% less time and for 85% less money. It was level with Superpowers in time, tokens and cost. It left 18 of 20 tickets clean, 1.7.0 and Superpowers 19. The agent alone was faster and left 15 clean. We make no claim that Forkwing beats Superpowers.

Back up the installed skill before upgrading and restore the backup to roll back. No data migration is needed.

## v1.7.0 · 2026-12-23

**Changed default.** The npm installer now adds 14 files instead of 41: `SKILL.md`, the guides and the notices. If you use the Python helpers, run `npx forkwing@latest add-helpers` after installing. The ZIP archive and the Skills CLI still include everything.

- Get clear work done without a planning phase. The rewritten skill asks a question only when the answer changes the result, and reads the coordination guides only for work that needs them.
- Move a project from Superpowers or Oh My OpenAgent with migrate.py. It lists open tasks, permission settings and test commands without copying their text or editing your files. Undo removes the index and keeps your later edits.
- Hand work to a fresh session with the session.export and session.import commands. They carry decisions, file hashes and open checks for one commit, and refuse a changed checkout.
- With the helpers, read large files in windows tied to one revision, and find direct Python, JavaScript and TypeScript dependencies.
- Ask the review command to reject Python that does not parse and missing entry points.
- Get the command list from the Python helper with --help. It used to wait for input.
- Use Forkwing in [Pi](https://github.com/redcode9/Forkwing/blob/lab/docs/compatibility.md#pi-activation-check) with the default installation. Pi has no built-in agents.
- See [what we checked on each host](https://github.com/redcode9/Forkwing/blob/lab/docs/compatibility.md). OpenCode can leave worker processes running after you stop it.

We [measured the skill with paid models](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/real-bugs.md). On 20 well-specified tasks, Claude Code alone, with Forkwing and with Superpowers solved all of them. Forkwing never loaded there, and the agent alone used the fewest tokens. We make no claim that Forkwing beats another workflow.

Back up the installed skill before upgrading and restore the backup to roll back. No data migration is needed.

## v1.6.0 · 2026-12-22

- Distinguish loaded and unloaded llama.cpp router entries when the server reports an explicit state. Keep missing or transitional state unknown.
- Ask recommend-local for optional advice using independently verified permissions, model pins, memory, context and task measurements. Remove the override to restore automatic advice.
- Replay real server checks and a synthetic comparison with fixed and cheapest choices. No model ranking or automatic switching.

The helper cannot enforce future spend or isolate a host. Existing workflows require no migration. Restore a backed-up skill directory to roll back. Earlier versions treat router load state as unknown.

## v1.5.0 · 2026-12-22

- Prepare and resume a reviewed Git commit with the optional integrate.py helper. Inspect a detached checkout without writing over the original files.
- Block on local edits or incomplete checkout creation. Keep the proposed diff available for manual recovery.
- Reproduce reservation races, supervisor death and deadline checks in a cooperating local fixture. Live host cancellation requires separate evidence.

No migration is required. Back up the installed skill before upgrading and restore it to roll back. Keep private journals with the version that created them. Review pending copies before removal.

## v1.4.0 · 2026-12-22

- Turn an issue summary into an editable plan. Block missing grants and keep one-file low-risk edits local.
- Require a failing base and passing regression for bug evidence. Separate pre-existing failures and reject changed protected tests.
- Produce a local review packet with a pinned diff, checks, risks and rollback. Stale approvals, self-approval and out-of-scope edits block completion.

The three new Python commands are optional. Existing installations need no data migration. Back up the skill before upgrading and restore the backup to roll back. The lead verifies identities and evidence. No command publishes a PR.

## v1.3.0 · 2026-12-22

- Replay a private run with the Python helper's explain command. Inspect retries, timeouts and pending checks without printing file paths or prompts.
- Reject duplicate receipts and show unknown usage when evidence is incomplete.
- Reproduce the CSV authorization and typo checks from the same starting file.
- Verify Codex child cancellation with a controlled loopback provider. Only local response bytes are budgeted. Live billing and comparative performance remain unverified.

Existing workflows need no migration. Back up the installed directory before upgrading. Restore it to roll back. Ledger v1 is optional and stores no records automatically.

## v1.2.0 · 2026-12-22

- Discover local model IDs from Ollama, LM Studio and llama.cpp on request. Adapt initial excerpts to the observed instance.
- Recognize Claude Opus 5.6 and Sonnet 5.6 on the Claude Platform.
- Show a CSV permissions example and public release replay in the README.

## v1.1.0 · 2026-12-22

- Check five competitive objectives with simultaneous bounds across repositories.
- Add optional conflict-aware batch selection and conservative model routing.
- Reject inconsistent usage counters and flag failed attempts as partial.
- Measure incremental context across pinned Flask and Click releases.
- Optionally prioritize estimated remaining task duration. Compare against depth on 500 synthetic graphs.
- Rehearse all five workflow slots with a sandboxed offline Python adapter on macOS.
- Check five-arm efficiency margins separately against both competitors. Keep legacy replay results descriptive.
- Set `import_root` to resolve Python imports under directories such as `src/` from the repository root.
- Suggest direct local Python imports for focused reads.
- Block retries when a newly installed file survives a staging cleanup failure.
- Accept full Git SHA-256 revisions in comparisons and check calibration sensitivity.
- Verify OpenCode 1.19.6 project skill discovery in an isolated installation.

## v1.0.0

- Added a project-local npx installer for Codex, Claude Code and OpenCode.
- Added four instruction styles, explicit result keys, structured recovery and scoped calibration.
- Added bounded repository tools, JSONL counters, role configuration adapters and a local Codex discovery check.
- Added an eight-project lab, five-arm comparison planner and matched-record validation.
- Verified native workers on a temporary project. See [compatibility](https://github.com/redcode9/Forkwing/blob/lab/docs/compatibility.md) for limits.

### Reliability and benchmarks

- Added paired comparison metrics, scoped guidance calibration and local host checks.
- Added incremental context with selective hashes and linked worktree inspection.
- Staged text patches before integration and blocked partially applied work for review.
