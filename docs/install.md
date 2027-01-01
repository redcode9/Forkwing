# Install Forkwing

Run one installation method from the target project. Review the skill before granting tools.

[redcode9](https://github.com/redcode9/Forkwing) maintains Forkwing. It sends no telemetry.
npm contacts its registry. Your host may send code, commands, results, pictures and reminders
to your model provider. [Local files and private reports](../SECURITY.md)

## Pin a release and install offline

Download
[forkwing-1.13.0.tgz](https://github.com/redcode9/Forkwing/releases/download/v1.13.0/forkwing-1.13.0.tgz).
In its folder check the SHA-256.
On Linux you can use `sha256sum -c -` in place of `shasum -a 256 -c -`.
Stop if the check fails.

```sh
echo "b96cab7bd2f3c33550747cff13af7de6b222d6be246206d267d032c588391fbc  forkwing-1.13.0.tgz" | shasum -a 256 -c -
```

Take that file to the offline machine. From the project root run

```sh
npx --offline --yes --ignore-scripts --package=/path/to/forkwing-1.13.0.tgz -- forkwing install
```

This installs Forkwing 1.13.0 for Codex. For another host, add the same
`--agent` option as below after `install`. To remove it offline, replace
`install` with `--remove` and keep the agent option.

## Install with npm

| Host | Command | Start with | Skill directory |
|---|---|---|---|
| Codex | `npx forkwing` | `$forkwing` | `.agents/skills/forkwing` |
| Claude Code | `npx forkwing --agent claude-code` | `/forkwing` | `.claude/skills/forkwing` |
| OpenCode 2 | `npx forkwing --agent opencode` | [`@forkwing`](https://opencode.ai/docs/skills/#loading) | `.opencode/skills/forkwing` |
| Pi | `npx forkwing --agent pi` | `/skill:forkwing` | `.agents/skills/forkwing` |

Choose one installation for Codex and Pi. Reopen the project and check that
the host lists Forkwing. Pi needs project trust. Existing skills and hooks stay in place.

| Command | What it needs |
|---|---|
| Install, `--remove` | Node.js 20+. For npx use npm too. |
| `check.py` | Python 3.9+ on macOS or Linux and your test tools. Git for comparisons, related tests, `--task`, `--all` and `--allow`. |
| `check.py --gate` | Python 3.9+ and Git. Without either the reminder stays quiet. |
| `look.py` | Python 3.9+ on macOS or Linux and Chrome, Chromium, Brave or Edge. On Linux print pictures need `pdftoppm`. |

### Run with a local model

**With a list of tasks** you need no special command. This is experimental. Install Forkwing for Pi or OpenCode 2
as above and ask as usual. If the model runs on this computer and you hand over two or more tasks,
a small project file tells the model to start the guided way. It does one task at a time,
runs your tests after each and takes back what breaks them. It can still break what no test covers. Commit your work first.
**Do not change files in the folder while it runs.** Forkwing cannot tell your changes from those of the model.
Everything it takes back is saved as a patch in `.git/forkwing`, and it prints the names at the end.
[Started with the command below, a 4B model solved 25 of 55 tickets in both rounds, and 18 and 2 alone](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/step-by-step.md).

It starts for a folder or file whose name contains a word like ticket, task, issue, bug or todo, with `.md` or `.txt` files,
or for a list in your request. For a single file with a list, say "do", "all" or "complete".
A request that ends with a question mark never starts it. The project needs Git and one commit.

The file is `.pi/extensions/forkwing.js` or `.opencode/plugins/forkwing.js`. Pi asks you to
trust the project first. OpenCode 1 reports that it cannot load the file and works on without it.
Forkwing takes every address on this computer for a local model, also a gateway that passes requests to a hosted one.
To switch this off, delete the file. If you have your own file with this name, Forkwing leaves it alone.
In Claude Code and Codex the model has to follow the written guide, and we have not tested that.
You can also start the guided way yourself:

```sh
python3 .agents/skills/forkwing/scripts/local.py run pi --tasks tickets
```

**For one request** there is a relay, and it is experimental. [Our development runs](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/local-relay.md) have not shown that
it helps, and four of 40 Ornith sessions broke working code.

Start a model that can call tools. Give it at least 16,384 tokens of context.
Run one command in your project with Python 3.9+ and your agent on `PATH`.
You need no provider account. This starts a chat without installing the skill
or saving provider settings. The relay passes a short file list, excerpts
from files you name and any test command it finds to the model. It can retry a looping reply and remind the
agent once about a missing edit or test.

| Agent | Command |
|---|---|
| Pi 1.11 | `npx forkwing --local pi` |
| OpenCode 1.19 (`opencode-ai`) | `npx forkwing --local opencode` |
| OpenCode 2.7 (`@opencode/cli`) | `npx forkwing --local opencode` |
| Claude Code 2.1.355 | `npx forkwing --local claude` |
| Codex 0.180.0 | `npx forkwing --local codex` |

Both OpenCode packages provide `opencode`. Check `opencode --version` if you have both.
Forkwing looks for `/v1/models` on 127.0.0.1 at ports 8080 (llama.cpp),
11434 (Ollama) and 1234 (LM Studio). For another port, including MLX,
add `--upstream http://127.0.0.1:8000`. If several models match, choose a
number in the terminal. In a script, give both `--upstream URL` and
`--model NAME` with the exact ID from the list. Put agent arguments after
`--`, as in `npx forkwing --local pi -- --print "What does this project do?"`.

The relay asks for up to 1,024 thinking tokens at first and 256 after a
tool result. Change both with `--think 384,64` or leave the server's limits
alone with `--think none`. If the relay cannot set a token limit, it warns
you once. [Relay options and counts](../skills/forkwing/references/local-models.md#compare-settings)

The server must accept requests without a key. Pi and OpenCode use Chat Completions,
Claude Code uses Messages and Codex uses Responses. Check that your server supports
the route your agent needs. A local address alone cannot keep a server, plugin or
shell command from sending data elsewhere. Review project plugins first, especially
on [OpenCode 2](https://github.com/redcode9/Forkwing/blob/lab/docs/compatibility.md#one-more-turn).

[What fits in memory and which settings change](../skills/forkwing/references/local-models.md)

### Ask once for the last check

Claude Code includes a Stop hook. To leave it out, install with
`npx forkwing --agent claude-code --no-gate`. For Codex, OpenCode 2 and Pi add `--gate` to opt in.
Review the file and `scripts/check.py` before trusting them. A reminder can cost
one model turn. Another session in the same checkout can get the reminder. [Gate limits](how-it-works.md#the-three-tools)

| Host | What runs and how to enable it |
|---|---|
| Codex 0.180.0 | The gate is opt-in. Review the project first. Each user must review and trust the Stop command from `.codex/hooks.json` in `/hooks`. Review changes there too. [Four gate checks passed](https://github.com/redcode9/Forkwing/blob/lab/docs/compatibility.md#one-more-turn) |
| OpenCode 2.7 | Read `.opencode/plugins/forkwing.js` before starting OpenCode. In our test `opencode run --standalone` ran it without asking. Leave out `--gate` on 1.x. |
| Pi 1.11 | Trust the project to load `.pi/extensions/forkwing.js`. Pi and Codex share the skill directory. Choose the host that should run the gate. |
| Claude Code | Review the Stop hook at the top of `.claude/skills/forkwing/SKILL.md` when asked. |

If a file such as `.codex/hooks.json` already exists, install without `--gate`. Forkwing does not merge hook files. Copying a skill or using the Skills CLI alone adds no gate.

For Codex, install at the Git root. The command stores a hash of that directory's path. It skips nested repositories and other checkouts. If you move the project, remove the old hook and [reinstall](#upgrade-or-remove) with `--gate`. Review the new command before trusting it.

To disable the gate, move only the file the installer added outside the project. If you have since added other hooks to that file, remove only the Forkwing entry. In Claude Code remove the lines from `hooks:` through `timeout: 30`. Restart the host.

### Claude Code with many other skills

Type `/forkwing` if Claude Code hides the description. With 293 other skills and no
description Forkwing loaded in [1 of 48 paid sessions](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/activation-rate.md#result-only-with-its-description).
After one explicit use we saw its description again.

### Codex shows only names

In Codex 0.179.0 we saw only skill names and paths in the model request.
Typing `$forkwing` included the whole skill. To give Codex a hint, install with
`npx forkwing --hint`. Only this option creates or appends to `AGENTS.md`.
It adds one line to the project rules. We have no activation rate for it.

> Use $forkwing for lists of independent tasks that need a joint check.

## Skills CLI

Use Node.js 24 and Git. The [Skills CLI](https://github.com/vercel-labs/skills) reads the skill directly from the repository.

```sh
npx skills add redcode9/Forkwing --skill forkwing -a codex
```

Omit `-a codex` to choose agents interactively. To use a checkout instead of fetching the remote, substitute its absolute path for `redcode9/Forkwing`.

## Upgrade or remove

Run `npx forkwing@latest --remove` with the same agent option, for example
`npx forkwing@latest --remove --agent pi`. The installer checks `installed.json`
and removes only known files that still match the record, including the gate.
It restores an unchanged `AGENTS.md` to its previous state. If you edited the file,
it keeps it and tells you. Remove the hint yourself in that case.

[Logs, reports and pictures](../SECURITY.md) stay on disk. Check them before
deleting anything.

To upgrade from 1.12.1 or later, run the removal step above. If the skill folder
remains, move it outside the skills directory to save your edits. Reinstall with
`npx forkwing@latest` and your original options. Compare your edits with the new
files and restart the host.

Older installs have no record. Move their skill directory outside the skills folder
and [disable any separate gate](#ask-once-for-the-last-check). For the Skills CLI,
use its own removal command.

## Release policy

Finished work collects on `develop` until it is worth a release. An urgent fix gets a release of its own.

The only release tag format is `vX.Y.Z`. Set the corresponding numeric `X.Y.Z` in package.json, update the changelog and examples, and run `npm test` and `python3.11 -m unittest discover -s tests -v`. The ZIP builder and tag CI reject noncanonical versions and mismatched tags. A passing tag build uploads the ZIP, checksum and npm tarball as workflow artifacts. Publish only the verified tag artifacts after main and tag CI pass. Then download the package from GitHub and from npm and compare the SHA-256 of both with the tag build.

```sh
python3.11 .github/package_skill.py
npm pack --ignore-scripts --pack-destination out
```
