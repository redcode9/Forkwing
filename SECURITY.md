# Security

**Found a problem?** Please report it privately: open the [Security tab](https://github.com/redcode9/Forkwing/security) of this repository and choose "Report a vulnerability". Do not open a public issue for it.

**What Forkwing can do on your computer.** It is a folder of instructions and Python scripts, and for OpenCode one optional plugin in JavaScript. It has no server, sends nothing to us or others and needs no key. Your coding agent decides what may run and asks you as always, with the two exceptions below that run by themselves: the hook and the plugin.

- `check.py` runs the test commands that your agents used, with your rights. It writes to the temporary folder. Into `.git` it writes a small folder that says which tasks still need the last check, and with `--model` one file with counts.
- `look.py` opens a local page in a browser without a window and with an empty profile. Give it test data only, because it presses buttons and answers questions with OK.
- In Claude Code a hook runs `check.py --gate` when the agent wants to finish. It can keep the agent at work once. It changes no files of your project.
- The plugin for local models comes only with `add-local`. It asks the address of your model server whether the model runs there, and runs quick syntax checks on edited files. If the model stops after a change without testing it, the plugin repeats the last test command that the model has run in this session, **without asking you again**, with everything that was chained to it. Delete `.opencode/plugins/forkwing.js` if you do not want that.

**What it cannot do.** It is no sandbox. If you let an agent run untrusted code, Forkwing does not protect you from that code.
