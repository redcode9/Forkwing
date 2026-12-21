# Repository inspection

Run commands from the repository root. The CLI accepts only `.` for root.

- `repository.scan` with `{"root":".","limit":100}` lists files.
- `repository.map` with `{"root":"."}` also identifies test paths.
- `repository.context` with `{"root":".","path":"src/main.py","start":1,"lines":40}` reads a file excerpt.
- `repository.changes` with `{"root":"."}` lists Git status.
- `repository.diff` with `{"root":".","path":"src/main.py"}` shows the working-tree diff for one file.

Scans omit hidden directories, common dependency directories, symlinks, and common secret file names. Results have a maximum of 500 paths. Context reads at most 64 KiB and returns at most 200 lines. Diffs are capped at 64 KiB. Git operations require a local .git directory (linked worktrees are unsupported) and disable external diff and text conversion. Diff requires an existing regular file and excludes staged-only changes. These name-based exclusions do not guarantee that ordinary files contain no secrets.
