# Install Forkwing

Run one installation method from the target project. Review the skill before granting tools.

## Skills CLI

Use Node.js 24 and Git. The [Skills CLI](https://github.com/vercel-labs/skills) reads the skill directly from the repository. This route needs access to GitHub and the skills package on npm. It does not depend on a separate Forkwing npm release.

```sh
npx skills add redcode9/Forkwing --skill forkwing -a codex
```

Omit `-a codex` to choose agents interactively. To use a checkout instead of fetching the remote, substitute its absolute path for `redcode9/Forkwing`.

## Forkwing installer

The included installer uses Node.js 20+ and the standard library. It writes one project directory, leaves global settings alone and refuses to replace an existing installation. Select one destination.

| Option | Project directory |
|---|---|
| Default or `--agent codex` | `.agents/skills/forkwing` |
| `--agent claude-code` | `.claude/skills/forkwing` |
| `--agent opencode` | `.opencode/skills/forkwing` |

For a local archive, use the absolute path to the downloaded file.

```sh
npx --offline --yes --package=/path/to/forkwing-1.0.0.tgz -- forkwing install
```

Install the [v1.0.0 release](https://github.com/redcode9/Forkwing/releases/tag/v1.0.0) directly from its Git tag.

```sh
npx redcode9/Forkwing#v1.0.0 install --agent claude-code
```

The short registry command `npx forkwing@1.0.0 install` requires a verified npm publication by the project owner. Check the registry owner first. Until published, use the Skills CLI or local archive.

## Upgrade or remove

For an installation made by the Forkwing installer, move the directory outside the skills search path before reinstalling. This preserves local edits.

```sh
backup=$(mktemp -d) && mv .agents/skills/forkwing "$backup/forkwing"
```

Replace the directory with the one from the table if necessary. For Skills CLI installations, use its removal command and review the selected agents.

## Release policy

The only release tag format is `vX.Y.Z`. Set the corresponding numeric `X.Y.Z` in package.json, update the changelog and examples, and run `npm test` and `python3.11 -m unittest discover -s tests -v`. The ZIP builder and tag CI reject noncanonical versions and mismatched tags. A passing tag build uploads the ZIP, checksum and npm tarball as workflow artifacts. npm publication is a separate maintainer action.

```sh
python3.11 bench/package_skill.py
npm pack --ignore-scripts --pack-destination out
```
