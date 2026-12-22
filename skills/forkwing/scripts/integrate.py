"""Prepare and resume a reviewed change outside the source checkout."""
import argparse
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

sys.dont_write_bytecode = True  # keep the project checkout clean
from recovery import journal  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    prepare = commands.add_parser('prepare')
    prepare.add_argument('directory', type=Path)
    prepare.add_argument('repository', type=Path)
    prepare.add_argument('base')
    prepare.add_argument('candidate')
    commands.add_parser('resume').add_argument('directory', type=Path)
    args = parser.parse_args()
    directory = args.directory.resolve()
    database = directory / 'journal.db'
    try:
        if args.command == 'prepare':
            repo = args.repository.resolve()
            if directory.is_relative_to(repo):
                raise ValueError('choose a private directory outside the source')
            directory.mkdir(mode=0o700)
            journal.initialize(database, repo, args.base)
            journal.prepare(database, 'review', args.base, args.candidate)
            print(json.dumps(dict(state='prepared', commit=args.candidate)))
        else:
            if not database.is_file() or database.is_symlink():
                raise ValueError('missing private journal')
            state = journal.recover(database, 'review')
            print(json.dumps(dict(state=state, commit=journal.head(database),
                                  workspace=str(journal.workspace(database)))))
    except journal.Conflict as error:
        print(json.dumps(dict(state='blocked', reason=str(error), diff=error.diff)))
        return 1
    except (ValueError, OSError, sqlite3.Error, subprocess.CalledProcessError) as error:
        print(json.dumps(dict(error=str(error))), file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
