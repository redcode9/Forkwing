# Security

[redcode9](https://github.com/redcode9/Forkwing) maintains Forkwing.
[Report a vulnerability privately](https://github.com/redcode9/Forkwing/security/advisories/new).
Keep secrets and user data out of reports.

## What leaves the machine

Forkwing has no telemetry or API key. [Check the release checksum and install offline](docs/install.md#pin-a-release-and-install-offline)
to avoid a registry request. npm otherwise downloads the package and may cache it.
Your host can send instructions, code, commands, test output, screenshots and
reminders to your model provider. Tests and pages can make their own network
requests. Forkwing does not sandbox them.

`--local` starts an HTTP server that listens only on loopback. The relay
forwards requests to a model server on loopback. It can include file names,
a test command and source excerpts from files named in your task. The model
server can still make its own network requests.

## Files and commands

- `check.py` runs shell commands with your rights. Review saved commands before
  replaying them. The temporary directory can hold logs in `fw-check-*` and
  commands and environment values in `fw-tasks-*`. Sessions in the same checkout
  can share commands. Check the task list before using `--all`. A successful
  `--all` clears the commands it ran. Git holds reports in
  `.git/forkwing` and optional counts in `.git/forkwing-models.json`.
- `local.py run --tasks` runs the tests of your project and takes back changes that fail them,
  also changes that you make meanwhile. It saves them as patches in `.git/forkwing`.
  A list in a request to a local model is kept there as `request.md`.
- `look.py` clicks and types in a fresh browser profile. A local page can still
  contact real services. Use disposable data. Alerts get OK. Other dialogs get
  Cancel unless you specify `--test-data`. Pictures stay in `.look/`.
  If startup fails, set `FORKWING_BROWSER` to a browser that can run here.
- `--remove` leaves these files alone. After all sessions stop, inspect them
  and delete only your own runs. The install record detects accidental edits.
  Anyone who can change the checkout can also rewrite that record.
  `--allow` checks Git changes before the commands start. It does not check the
  install record. Review installed files and changes made during tests yourself.

## Automatic checks

Claude Code includes a Stop hook unless you install with `--no-gate`. Pi and OpenCode get one project file with every installation. It runs `local.py note` for each request if the provider has a base URL. With [`--gate`](docs/install.md#ask-once-for-the-last-check) the file also runs the gate, and Codex gets one too. These files can run code with your rights. Review the project, the file and the Python script it calls. A change to the script can change what runs even when the hook text stays the same.

- **OpenCode 2.7.0 ran project code without asking.** In a fresh home, `opencode run --standalone` loaded the plugin on its first run. Review project plugins before starting OpenCode.
- Pi requires project trust. For the optional Codex gate, each user must trust the project and separately review and trust the hook in `/hooks`. The installer grants neither. The Codex probe uses a temporary home. Trust there does not carry over to your project. The probe records whether Codex saved project trust and a hook hash.
- The Codex command checks the Git root against a hash of the installation path before starting the script. It skips a redirected script and the gate ignores events from another Git root. The hash does not protect the contents of the checkout. [What we tested](https://github.com/redcode9/Forkwing/blob/lab/docs/compatibility.md#one-more-turn)

The gate runs `python3 -I .../check.py --gate` and Git. It reads checkout reports, Git state and changed files. It can remove reports it has used. It does not run the saved test commands. Another session in the same checkout can get your reminder.

The reminder can include a relative script path, task labels and failed commands. It repeats these commands as your agent ran them, with any folder names in them, and shortens long ones. Your provider can receive that text and charge for the extra turn. Treat it as project data. Review commands before running them.
