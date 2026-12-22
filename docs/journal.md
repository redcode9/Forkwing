# Resume a reviewed change in a private checkout

Use a private local directory outside the repository. Keep both full Git commits reachable in the trusted source repository for the entire run. SQLite does not retain Git objects. Start with a clean checkout at the base. The journal refuses untracked and ignored files, staged changes, hidden index entries and candidates containing anything except regular files. Use a disposable clean clone for projects with build artifacts.

Call `initialize(database, repository, base)` once and `prepare(database, operation, base, candidate)` for a new operation ID. The journal stores the exact revisions, steps, affected file modes and digests, and a fresh destination. Call `recover(database, operation)` for an ungated operation. Use checkpoint acceptance for supervised work.

Inspect `workspace(database)` and `head(database)` before continuing. On success they select the verified detached checkout and commit. Original files, refs and index stay in place. A repeat returns the recorded outcome without rewriting files. A separate merge into the original repository requires a fresh review of local changes. No check can lock out arbitrary editors after the last read.

On `Conflict`, keep both directories. Inspect the proposed patch in `error.diff` locally and compare with `git status --ignored` and `git diff HEAD` in the affected checkout. Review any partial destination in the private directory. Preserve drafts, reconcile in a clean clone and prepare a fresh operation with a new ID. Never reset a user's tree to resume. Remove private copies only after reviewing their contents and completing the run.

## Crash matrix

Run `python3.11 -m unittest discover -s tests -p test_journal.py`. Each row uses a fresh repository. The test process exits with code 73 at the indicated boundary.

| Interruption | Selected on restart | Next recovery |
|---|---|---|
| After creating new | Base | Refuse with diff |
| After replacing replace | Base | Refuse with diff |
| After renaming old to renamed | Base | Refuse with diff |
| After deleting remove | Base | Refuse with diff |
| After verifying the candidate, before SQLite commit | Base | Verify existing private checkout and select once |
| After SQLite commit | Candidate | Return prior outcome, preserve later edit |

SHA-256 over sorted fixture filenames and bytes, each followed by NUL, stays `2dbdbc0b12806aca3f28598839d7b9c02cbddde9dd401482b72bc6720e1d6471` in the source before and after a successful integration. The selected private checkout hashes to `f05c5380c180f07c0132b2176dd3f8d806598969514e75257d43a2ebe8114876`. Tests also race two recoveries, reject source drift and check a new draft written during materialization. The experiment covers process death on local storage. Power loss, network filesystems and malicious local processes are outside its scope.
