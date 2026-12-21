Use $forkwing in a project with .agents/skills/forkwing installed.
Use the host's available native tools only. Inspect role overrides and limits.
A model list describes candidates. A role or session setting is configuration.
Record an observation only from explicit host identity for this agent and turn.
Re-resolve on changes. Never launch another session to identify this one.
Treat exec JSONL turn.completed usage as scoped to the reported turn.
Child coverage requires separate evidence.

For existing exec JSONL use codex-events on stdin. It consumes one stream exactly
once, discards item bodies and reports only observed turn counts and counters.
Missing usage returns null totals. Child coverage is always unknown here. A nonzero
exit indicates error events or malformed input. Never launch exec to get the
identity of another session. For structured fixtures use adapt with runtime,
events and a list of expected child IDs under children.
