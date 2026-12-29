# Install Forkwing

Run one installation method from the target project. Review the skill before granting tools.

## Install with npm

Run the [Forkwing installer](https://www.npmjs.com/package/forkwing) with Node.js 20+.

```sh
npx forkwing@latest
```

The [npm page](https://www.npmjs.com/package/forkwing) shows the version on npm.

For a reproducible installation, replace `@latest` with `@1.10.1`. To select another host, append `--agent claude-code` or `--agent opencode`.

The installer writes one project directory, leaves global settings alone and refuses to replace an existing installation.

| Option | Project directory |
|---|---|
| Default or `--agent codex`, also for Pi | `.agents/skills/forkwing` |
| `--agent claude-code` | `.claude/skills/forkwing` |
| `--agent opencode` | `.opencode/skills/forkwing` |

### Claude Code with many other skills

Type `/forkwing` once after the installation if you have dozens of other skills. Forkwing loads by itself because the model reads its description. Claude Code gives the list of all skills [1% of the model's context](https://code.claude.com/docs/en/skills#skill-descriptions-are-cut-short) and drops descriptions beyond that, first those of the skills that you use least. A new skill then shows only its name.

We checked the requests of Claude Code 2.1.358 with a local server, without a model. With 60 more skills of a public pack every description was there, and with 80 the first ones were missing. With 293 Forkwing had lost its own, and then it [loaded by itself in 1 of 48 paid sessions](tests/activation-rate.md#result-only-with-its-description) instead of 47. After one `/forkwing` it was back, also in the next session. These numbers are for Sonnet 5.6. A model with a smaller context has room for fewer skills: with Sonnet 4.5 and Haiku 4.5 the description was gone with 20 more.

The description can disappear again if you use many other skills more often. If Forkwing stops loading by itself, call it by name. You can also raise `skillListingBudgetFraction` in your settings, which costs context in every session.

### Codex shows only names

Start your request with `$forkwing`. Since version 0.176.0 Codex gives the model [only the name and place of each skill](https://learn.chatgpt.com/docs/build-skills#skill-descriptions-in-codex-cli), not what it is for, even if Forkwing is your only skill. We saw the same in the requests of Codex 0.179.0 with a local server and without a model. With `$forkwing` the whole skill was in the request.

We have not measured how often a model picks Forkwing by its name alone in Codex. In Claude Code that happened in [1 of 48 sessions](tests/activation-rate.md#result-only-with-its-description). To put descriptions back into the list, add this to `~/.codex/config.toml` and restart Codex. It applies to all your skills and costs context in every session. With hundreds of skills Codex still cuts them short, and next to 293 others only the first words of ours were left.

```toml
[features]
omit_skill_descriptions = false
```

### Claude Code asks about a hook

The installed skill holds one hook. When your agent wants to finish, it runs `check.py --gate`, which reads the last test results and can keep the agent at work once. [What it looks at](how-it-works.md#the-three-tools). To turn it off, delete the lines from `hooks:` to `timeout: 30` at the top of `.claude/skills/forkwing/SKILL.md`. Other agents have no such hook yet, there the skill only asks for the last test.

### A model on your own computer

In OpenCode add one plugin that helps small models with short instructions, the right test command and a syntax check after each edit.

```sh
npx forkwing@latest add-local
```

It writes `.opencode/plugins/forkwing.js` and does nothing for cloud models. Delete the file to remove it. [What we measured](tests/local-hardware.md)

### Optional helpers

The installer adds only `SKILL.md`, the guides, the notices and two scripts, `scripts/check.py` and `scripts/look.py`. That is all an agent needs for normal work. Versions through 1.6.0 installed everything.

`check.py` runs your test commands now and on the last commit and says which failures are new. It needs Python 3.9 or newer on Linux or macOS. Run it with `--help` for the options.

Some guides offer optional Python tools, for example to move from another workflow or to recover an interrupted integration. Add them to an existing installation when you want them.

```sh
npx forkwing@latest add-helpers
```

Use the version that you installed. For 1.10.1 that is `npx forkwing@1.10.1 add-helpers`. Append the same `--agent` option as for the installation. The command never replaces a file. Upgrading from 1.6.0 with the [steps below](#upgrade-or-remove) and then running it gives you all previous tools again. The ZIP archive and the Skills CLI still include them.

## Move from another workflow

Already using Superpowers or Oh My OpenAgent? The [migration guide](../skills/forkwing/references/migration.md) records your open tasks, permissions and test commands without editing your files. You can preview it and undo it.

## Offline or Git installation

For a local archive, use the absolute path to the downloaded file.

```sh
npx --offline --yes --package=/path/to/forkwing-1.10.1.tgz -- forkwing install
```

Install the [v1.10.1 release](https://github.com/redcode9/Forkwing/releases/tag/v1.10.1) directly from its Git tag.

```sh
npx redcode9/Forkwing#v1.10.1 install --agent claude-code
```

## Skills CLI

Use Node.js 24 and Git. The [Skills CLI](https://github.com/vercel-labs/skills) reads the skill directly from the repository.

```sh
npx skills add redcode9/Forkwing --skill forkwing -a codex
```

Omit `-a codex` to choose agents interactively. To use a checkout instead of fetching the remote, substitute its absolute path for `redcode9/Forkwing`.

## Upgrade or remove

For an installation made by the Forkwing installer, move the directory outside the skills search path before reinstalling. This preserves local edits.

```sh
backup="$HOME/forkwing-backup-$(date +%Y%m%d-%H%M%S)"
mkdir "$backup" && mv .agents/skills/forkwing "$backup/" && echo "Saved in $backup"
```

For rollback, move the new installation aside and restore the backup to the original path. Replace the directory with the one from the table if necessary. For Skills CLI installations, use its removal command and review the selected agents.

## Release policy

Finished work collects on `develop` until it is worth a release. An urgent fix gets a release of its own.

The only release tag format is `vX.Y.Z`. Set the corresponding numeric `X.Y.Z` in package.json, update the changelog and examples, and run `npm test` and `python3.11 -m unittest discover -s tests -v`. The ZIP builder and tag CI reject noncanonical versions and mismatched tags. A passing tag build uploads the ZIP, checksum and npm tarball as workflow artifacts. Publish only the verified tag artifacts after main and tag CI pass. Check both public channels with the [distribution verifier](older/experiments.md#fw-01--public-release-check).

```sh
python3.11 bench/package_skill.py
npm pack --ignore-scripts --pack-destination out
```

## Check the installation

Open `SKILL.md` in the project directory listed above. Check that the front matter contains `name: forkwing`. Reopen the project in a fresh session and ask the host to list project skills. An installed file alone cannot prove the agent loaded it.

If the skill is missing, check the project root and host column first. If the installer reports an existing directory, review the [backup steps](#upgrade-or-remove). If a parent is a symlink, inspect the destination before choosing a real project directory. Avoid installing globally to work around discovery failures.

The host controls tools, network access and workers. Review each request for access. Forkwing needs no separate provider key. The optional helper requires Python 3.11 or newer. Without it, the agent can follow the same checks manually.
