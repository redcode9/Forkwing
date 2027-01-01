# Work with a local model

[Start your agent](https://github.com/redcode9/Forkwing/blob/main/docs/install.md#run-with-a-local-model)
with a model that can call tools. Try one small change with a test first.

## What fits

These are starting points for 4-bit models. Leave room for the system, your
editor and the conversation. Longer conversations take more memory.

| Memory | What to try | What we measured |
|---|---|---|
| 16 GB | A 4B model on one file | On a 16 GB Mac with Ling 3.0 tiny, OpenCode alone solved 6 of 16 runs. Our earlier plugin solved 5 and took longer. |
| 32 GB | A 9B model such as Ornith | Estimate only |
| 64 GB | A 35B model such as Qwen4-35B-A3B | Estimate only |

[The 16 GB test](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/local-hardware.md)
used a 4.8 GB model file. It did not test this relay.

## A list of tasks (experimental)

Run `python3 [skill folder]/scripts/local.py run [pi, opencode, claude or codex] --tasks [files or folder]`.
Each task gets a fresh session and its own test run. Work that fails the tests
is taken back. What no test covers can still break.
Nobody may change files in the folder while it runs. All work that is taken back is saved
as a patch in `.git/forkwing`, and the names are printed at the end. [Qwen3 4B solved 25 of 55 tickets this way in both rounds, and 18 and 2 alone](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/step-by-step.md).
"Done" means that the tests pass. It was right for 41 of 72 tickets, so read the changes.

## One request

The relay is experimental. [Our development runs](https://github.com/redcode9/Forkwing/blob/lab/docs/tests/local-relay.md)
have not shown that it helps. Four of 40 Ornith sessions with the relay broke
working code. None did without it. Commit your work before you start.

## What changes for one run

Forkwing uses temporary agent settings. Expect first-run questions about
trust or appearance. Save any notes you need before you quit. Your usual
personal settings and chat history may be missing in this session.

| Agent | How Forkwing saves context |
|---|---|
| [Pi](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/cli.md) | Starts offline with MCP off. Reserves 4,096 tokens for compaction instead of the full 16,384. |
| [OpenCode 1](https://opencode.ai/v1/docs/config/) | Uses `--pure` to skip external plugins. Disables the title and summary agents and the task tool. |
| [OpenCode 2](https://opencode.ai/docs/cli/) | Uses a private server with `--standalone`. Disables the title and summary agents and denies subagents. Project plugins can still run. |
| [Claude Code](https://code.claude.com/docs/en/env-vars) | Skips title generation and auto memory. Keeps file tools, Bash and Skill. Caps replies at 4,096 tokens. |
| [Codex](https://developers.openai.com/codex/config-reference/) | Turns off web search, image generation and multiple agents. |

## Compare settings

Put relay options before the agent arguments. For example, to try a smaller
thinking budget in Pi, run `npx forkwing --local pi --think 384,64`.

The default is `--think 1024,256`. The first number limits thinking tokens
on the initial answer. The second applies after a tool result or reminder.
The relay asks llama.cpp for these limits. Other servers may only let it
lower the effort or turn thinking off. Check stderr for a warning.
`--think none` leaves the budget to the host and server.

Use `--without` to skip one or more steps, for example `--without loop,finish`.
Even with all steps off, the relay turns Claude Code's tool references into
text. It replaces each image with a short note only when the server reports
`vision: false` in `/props`.

| Step | What it does |
|---|---|
| `think` | Sets the thinking budget when the server supports it. |
| `loop` | Retries an empty, thought-only or repeating answer once, before any text reaches the agent. It asks for thinking off even with `--think none`. |
| `slim` | Removes unused tools such as the browser unless instructions or earlier calls mention them. |
| `start` | Adds a short file list, excerpts from named files and a test command when it finds one. |
| `finish` | Sends at most one automatic note per turn. The model decides whether the user allowed more work. |

After a file changes, the relay looks for an edit or shell result in this
turn. It skips reminders in plan mode and waits for running tests to exit.
If the last test failed or no test ran after the change, the note quotes
the last test command in the conversation, including its arguments.
If there is none, the relay uses a command it finds in the project.
Without a known command it stays quiet.

The reminder can be wrong in two known cases. If a command only writes a test
command into a file, the relay counts it as a test run. A later note can
then tell the model to run that command, even one like
`pytest --update-snapshots`. Use `--without finish` when you write shell
examples. If a pipe such as `pytest | tail` hides the failed exit code, the
relay counts the test as passed. A missing reminder proves nothing. Read the
test output yourself.

If no file changed, the relay can send a note when the agent offers an edit
tool or a shell that can write files. It skips plan and read-only modes.
The answer must be under 400 characters and must
not end in a question mark. It skips follow-up requests under 40 characters.
The relay cannot tell whether you asked the model to wait. The note tells
the model to leave files alone in that case. Use `--without finish` to skip it.

The first answer streams as usual. The relay holds the retry until it
finishes. If the retry breaks off or has no text or tool calls, the
agent gets the first answer.

For a comparison, start the relay from a checkout. Point your client at the
URL on the first line. Set `--timeout` to the turn limit in seconds so reminders
stop at 80% of that time.

```sh
python3 skills/forkwing/scripts/local.py serve --upstream http://127.0.0.1:8080 --project . --think 1024,256
```

Send SIGTERM to the printed PID. The last line is JSON. `requests` counts
client POSTs, excluding internal retries. `tool_answers_kept` counts replies
with tool calls, including retries. A reply of “Done.” counts as zero even
when the agent offers tools. `loops_stopped` and `finishes` count retries
and reminders respectively. `tools_removed` counts definitions removed across
requests. `characters_added` counts project facts and reminder or retry text.

## If you are the local model

1. Do all tasks yourself, one after the other. One computer serves one agent well and two badly.
2. Read the task and only the files it names. Use a search to find who calls a function before you change it. Do not read a whole folder.
3. Change a few lines at a time. Look at each edit once and run the tests after each task.
4. If the same step fails twice, stop repeating it. Read the error again, then change something else.
5. At the end compare every sentence of the task with your code and run all tests once.

## If a cloud model leads

Give the local model one clear task with a test. Check all changes together. Take over after two failed repairs in a row.

If the user wants that nothing leaves the computer, never hand a task to a hosted model, also not after a failure. An address on this computer proves nothing, because it may pass everything on. Say so if you cannot be sure.

## Limits

If tool calls fail, tell the user what happened and let them choose another model.
