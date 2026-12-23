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

Loading was checked on 1.0.8 with a scripted model, workers were not. Hermes reads
`.agents/skills/forkwing` inside a Git checkout after the user runs `hermes skills trust`
there. Load it with `/forkwing`. By its documentation `delegate_task` starts up to 10 workers by default and stopping a turn does not cancel a
background batch. Keep the lower limits of this skill.
