Default to generic, local execution. Ask the host for scoped signals only if
available. Leave missing capabilities null. Check instructions, permissions,
data boundaries and tools separately. Never infer identity from style or latency.

## Pi

Checked on 1.11.0 with a scripted model. Pi reads `.agents/skills/forkwing` only after
the user trusts the project, or for one run with `pi --approve`. Load it by name with
`/skill:forkwing`. Pi has no built-in agents and does not ask before a tool call. Do the
work in one session unless an extension provides agents with known limits. Use a system
sandbox for risky commands.

## Hermes

Loading and workers were checked on 1.0.8 with a scripted model. Hermes reads
`.agents/skills/forkwing` inside a Git checkout after the user runs `hermes skills trust`
there. Load it with `/forkwing`.

Put all workers in one `delegate_task` call. They run side by side in your checkout, so
give each its own files. In a chat the call returns at once: end your turn, and the
reports arrive as one new message. Only then run `check.py --all`. A single query such as
`hermes chat -q` waits for the workers and allows two in total. A call with more starts
none, so send two and do the rest yourself. By its documentation, stopping a turn does
not stop background workers, but `/stop` does.
