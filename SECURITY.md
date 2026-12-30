# Security

**Found a problem?** Please report it privately: open the [Security tab](https://github.com/redcode9/Forkwing/security) of this repository and choose "Report a vulnerability". Do not open a public issue for it.

**What Forkwing can do on your computer.** It has no server and needs no key. Your host controls which tools the agent can use. An installed gate can run automatically.

- `check.py` runs the test commands that your agents used, with your rights. It writes to the temporary folder. Into `.git` it writes a small folder that says which tasks still need the last check, and with `--model` one file with counts.
- `look.py` opens a local page in a browser without a window and with an empty profile. Give it test data only, because it presses buttons and answers questions with OK.

## Automatic checks

Claude Code reads a Stop hook from the installed skill. With [`--gate`](docs/install.md#ask-once-for-the-last-check), other hosts get one project file. These files can run code with your rights. Review the project, the file and the Python script it calls. A change to the script can change what runs even when the hook text stays the same.

- **OpenCode 2.7.0 ran project code without asking.** In a fresh home, `opencode run --standalone` loaded the plugin on its first run. Review project plugins before starting OpenCode.
- Pi requires project trust. For the optional Codex gate, each user must trust the project and separately review and trust the hook in `/hooks`. The installer grants neither. The Codex probe uses a temporary home. Trust there does not carry over to your project. The probe records whether Codex saved project trust and a hook hash.
- The Codex command checks the Git root against a hash of the installation path before starting the script. It skips a redirected script and the gate ignores events from another Git root. The hash does not protect the contents of the checkout. [What we tested](docs/compatibility.md#one-more-turn)

The gate runs `python3 -I .../check.py --gate` and Git. It reads local reports, Git state and changed files. It can remove reports it has used. It does not run the saved test commands.

The reminder can include a relative script path, task labels and failed commands. In commands the gate strips the project root and replaces home folders such as `/Users/NAME` and `/home/NAME` with `~`. Other paths and arguments can still appear. Your provider can receive that text and charge for the extra turn. Treat it as project data. Review commands before running them.

**What it cannot do.** It is no sandbox. If you let an agent run untrusted code, Forkwing does not protect you from that code.
