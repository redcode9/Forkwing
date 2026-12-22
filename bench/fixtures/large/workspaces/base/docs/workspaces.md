# Workspaces

- Every user has a `workspace`, for example `dict(name='ann', workspace='red')`. A user without one, or with an empty one, gets `PermissionError` for every action. Never fall back to a default.
- A note belongs to the workspace of the user who added it. Note IDs stay unique across the installation.
- For `handle`, a note in another workspace does not exist: `KeyError` with the same message as an unknown ID. Reading, editing, deleting and sharing all follow this rule.
- `list`, `search` and `export` return only notes of the user's workspace.
- A share link opens its note for anyone who has the token, from any workspace. A link to a deleted note is a `KeyError`.
- A digest covers the workspace the user had when it was queued.
- Data saved before this change has no workspace: notes in an old snapshot and digests in an old queue belong to `main`. `load` accepts old and new snapshots. `dump` writes the workspace of every note.
