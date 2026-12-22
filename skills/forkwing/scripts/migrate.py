"""Index what another workflow left in a project. Undo leaves the project as it was.

The index holds file names, hashes, line numbers, counts and names from fixed lists.
It never copies project text, so it cannot repeat a secret or an instruction.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import sys
import tempfile
import tomllib

LIMIT = 1_000_000  # bytes read per file
TOML_LIMIT = 200_000  # dotted keys make larger files slow
SHOWN = 100  # line numbers listed per file
IGNORE = '*\n'
CONFIGS = ('.claude/settings.json', '.claude/settings.local.json', 'opencode.json', 'opencode.jsonc',
           '.opencode/opencode.json', '.opencode/opencode.jsonc', '.omo/omo.json', '.omo/omo.jsonc',
           *(f'.opencode/oh-my-{n}.{e}' for n in ('openagent', 'opencode') for e in ('json', 'jsonc')))
FOLDERS = {'instructions': ('.omo/rules', '.sisyphus/rules', '.omo/notepads', 'docs/superpowers/specs'),
           'plans': ('docs/superpowers/plans', 'docs/plans', '.omo/plans', '.sisyphus/plans'),
           'progress': ('.superpowers/sdd',)}
DECISIONS = ('allow', 'ask', 'deny')
TOOLS = {name.lower(): name for name in (
    'Agent', 'Bash', 'Edit', 'Glob', 'Grep', 'LS', 'MultiEdit', 'NotebookEdit', 'Read', 'Skill', 'Task',
    'TodoWrite', 'WebFetch', 'WebSearch', 'Write', 'external_directory', 'doom_loop', 'question')}
MARKS = {'superpowers': ('superpowers',), 'oh-my-openagent': ('oh-my-openagent', 'oh-my-opencode')}
HOMES = {'superpowers': ('.superpowers', 'docs/superpowers'), 'oh-my-openagent': ('.omo', '.sisyphus')}
# Count anything that looks like a checkbox. A box in an example is reported too.
BOX = re.compile(r'[\s>]*(?:[-*+]|\d+[.)])\s*\[([^\]]?)\]')
EMPTY_BOX = re.compile(r'\[\s+\]')


def encode(value):
    return (json.dumps(value, indent=1) + '\n').encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def lines(numbers):
    return dict(count=len(numbers), lines=numbers[:SHOWN])


def present(path):
    """Unlike lexists, raise when a parent folder cannot be read."""
    try:
        path.lstat()
        return True
    except (FileNotFoundError, NotADirectoryError):
        return False


def loose_json(text):
    """Drop JSONC comments and trailing commas outside strings."""
    text = re.sub(r'("(?:\\.|[^"\\\n])*"?)|//[^\n]*|/\*.*?(?:\*/|\Z)', lambda m: m[1] or ' ', text, flags=re.S)
    return json.loads(re.sub(r'("(?:\\.|[^"\\\n])*"?)|,(?=\s*[}\]])', lambda m: m[1] or '', text))


def permissions(value):
    """Count decisions for known tools. Patterns and unknown names are only counted."""
    counts = Counter()
    if isinstance(value, dict):
        for key, item in value.items():
            if key in DECISIONS and isinstance(item, list):
                for rule in item:
                    name = re.match(r'\w*', rule)[0].lower() if isinstance(rule, str) else ''
                    counts[f'{key} {TOOLS.get(name, "other")}'] += 1
            else:
                tool = TOOLS.get(key.lower(), 'other')
                items = item.values() if isinstance(item, dict) else [item]
                for decision in items:
                    known = isinstance(decision, str) and decision in DECISIONS
                    counts[f'{decision if known else "setting"} {tool}'] += 1
    elif value is not None:
        counts['setting other'] += 1
    return dict(sorted(counts.items()))


class Index:
    def __init__(self, root):
        self.root, self.sources, self.skipped, self.blocked = root, {}, [], []
        self.found = {k: [] for k in ('instructions', 'settings', 'test_commands', 'plans', 'progress')}

    def skip(self, name, reason):
        self.skipped.append(dict(path=name, reason=reason))

    def read(self, name):
        path = self.root / name
        try:
            if not present(path):
                return None
            if not path.resolve().is_relative_to(self.root):
                self.blocked.append(name)
                return self.skip(name, 'link leaves the project')
            info = path.stat()
            if not stat.S_ISREG(info.st_mode):
                return self.skip(name, 'not a regular file')
            with path.open('rb') as handle:
                self.sources[name] = dict(sha256=hashlib.file_digest(handle, 'sha256').hexdigest(),
                                          mode=stat.S_IMODE(info.st_mode))
            if info.st_size > LIMIT:
                return self.skip(name, 'larger than 1 MB')
            text = path.read_bytes().decode('utf-8-sig')
            return text if '\0' not in text else self.skip(name, 'not UTF-8 text')
        except (OSError, RuntimeError, UnicodeError) as error:
            self.skip(name, 'unreadable: ' + type(error).__name__)

    def walk(self, folder):
        path = self.root / folder
        try:
            if not present(path):
                return
            if not path.resolve().is_relative_to(self.root):
                self.blocked.append(folder)
                return self.skip(folder, 'link leaves the project')
            if not path.is_dir():
                return self.skip(folder, 'not a directory')
        except (OSError, RuntimeError) as error:
            return self.skip(folder, 'unreadable: ' + type(error).__name__)

        def name(base, item):
            return Path(base, item).relative_to(self.root).as_posix()

        def failed(error):
            self.skip(name(error.filename, ''), 'unreadable: ' + type(error).__name__)
        for base, folders, files in os.walk(path, onerror=failed):
            folders.sort()
            for item in folders:
                if os.path.islink(os.path.join(base, item)):
                    self.skip(name(base, item), 'linked directory not followed')
            yield from (name(base, item) for item in sorted(files))

    def config(self, name):
        text = self.read(name)
        if text is None:
            return
        entry = dict(path=name, mentions=[w for w, marks in MARKS.items() if any(m in text for m in marks)])
        self.found['settings'].append(entry)
        try:
            data = loose_json(text)
            groups = [data.get(k) for k in ('permissions', 'permission', 'tools')]
            for key in ('agent', 'agents', 'mode', 'categories'):
                members = data.get(key)
                for member in members.values() if isinstance(members, dict) else ():
                    if isinstance(member, dict):
                        groups += [member.get(k) for k in ('permission', 'tools')]
            counts = Counter()
            for group in groups:
                counts.update(permissions(group))
            entry['rules'] = dict(sorted(counts.items()))
        except (ValueError, AttributeError, RecursionError):
            self.skip(name, 'malformed JSON; read it yourself')

    def commands(self):
        for name, pattern in (('package.json', None), ('pyproject.toml', None),
                              ('Makefile', r'(?:test[\w.-]*|check)[ \t]*:(?![:=])')):
            text = self.read(name)
            if text is None:
                continue
            try:
                if pattern:
                    found = [n for n, line in enumerate(re.split(r'\r\n|\r|\n', text), 1) if re.match(pattern, line)]
                    entry = lines(found) if found else None
                elif name == 'package.json':
                    entry = dict(run='npm test') if 'test' in json.loads(text).get('scripts', {}) else None
                elif len(text) > TOML_LIMIT:
                    self.skip(name, 'larger than 200 kB')
                    continue
                else:
                    tool = tomllib.loads(text).get('tool', {})
                    entry = dict(tables=[t for t in ('pytest', 'poe', 'hatch', 'tox', 'pdm') if t in tool])
                    entry = entry if entry['tables'] else None
                if entry:
                    self.found['test_commands'].append(dict(path=name, **entry))
            except (ValueError, AttributeError, TypeError, RecursionError):
                self.skip(name, 'malformed; read it yourself')

    def plan(self, name):
        text = self.read(name)
        if text is None:
            return
        opened, ticked, tasks, runs = [], 0, [], []
        for number, line in enumerate(re.split(r'\r\n|\r|\n', text), 1):
            box = BOX.match(line)
            if EMPTY_BOX.search(line) or box and box[1] not in ('x', 'X'):
                opened.append(number)
            elif box:
                ticked += 1
            if re.match(r'\s*#{1,6}\s+Task\s+\d', line):
                tasks.append(number)
            elif re.match(r'\s*Run:', line):
                runs.append(number)
        self.found['plans'].append(dict(path=name, open_boxes=lines(opened), ticked_boxes=ticked,
                                        task_headings=lines(tasks), run_lines=lines(runs)))


def scan(root):
    index = Index(root)
    for name in ('AGENTS.md', 'CLAUDE.md', '.claude/CLAUDE.md'):
        if index.read(name) is not None:
            index.found['instructions'].append(dict(path=name))
    for name in CONFIGS:
        index.config(name)
    index.commands()
    for kind, folders in FOLDERS.items():
        for folder in folders:
            for name in index.walk(folder):
                if kind == 'plans':
                    index.plan(name)
                elif index.read(name) is not None:
                    index.found[kind].append(dict(path=name))
    if index.read('.omo/boulder.json') is not None:
        index.found['progress'].append(dict(path='.omo/boulder.json'))
    mentioned = {w for entry in index.found['settings'] for w in entry['mentions']}
    record = dict(version=1, workflows=[w for w, homes in HOMES.items() if w in mentioned
                                        or any(os.path.lexists(root / h) for h in homes)],
                  **index.found, skipped=index.skipped, blocked=index.blocked,
                  sources=dict(sorted(index.sources.items())))
    return dict(record, digest=digest(encode(record)))


def home(root):
    parent = root / '.forkwing'
    for path in (parent, parent / 'migration'):
        if path.is_symlink() or path.exists() and not path.is_dir():
            raise ValueError(f'{path.relative_to(root)} must be a real directory')
    return parent, parent / 'migration'


def apply(root, expected):
    parent, folder = home(root)
    if folder.exists():
        raise ValueError('.forkwing/migration already exists')
    record = scan(root)
    if record['blocked']:
        raise ValueError('a link leaves the project; see blocked in the plan')
    if record['digest'] != expected:
        raise ValueError('a source changed since the plan; run plan again')
    record['created_parent'] = not parent.exists()
    record['seal'] = digest(encode(record))
    parent.mkdir(exist_ok=True)
    # Rename a complete directory into place. An interruption leaves only partial-*.
    partial = Path(tempfile.mkdtemp(prefix='partial-', dir=parent))
    try:
        for name, data in (('.gitignore', IGNORE.encode()), ('record.json', encode(record))):
            with (partial / name).open('xb') as handle:
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
        os.rename(partial, folder)
    except OSError:
        shutil.rmtree(partial, ignore_errors=True)
        raise
    return dict(created='.forkwing/migration')


def sealed(folder):
    """Return the record only if the directory holds exactly what apply wrote."""
    try:
        if {p.name for p in folder.iterdir()} != {'.gitignore', 'record.json'} or any(
                p.is_symlink() or not p.is_file() for p in folder.iterdir()):
            return None
        data = (folder / 'record.json').read_bytes()
        record = json.loads(data)
        seal = record.pop('seal')
        same = digest(encode(record)) == seal and encode(dict(record, seal=seal)) == data
        return record if same and (folder / '.gitignore').read_bytes() == IGNORE.encode() else None
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError):
        return None


def undo(root):
    parent, folder = home(root)
    if not folder.exists():
        raise ValueError('nothing to undo')
    record = sealed(folder)
    if not record:
        raise ValueError('.forkwing/migration was edited or is not a complete record; nothing was removed')
    now, old = scan(root)['sources'], record['sources']
    # Move it aside first. An interruption then leaves only partial-*.
    partial = Path(tempfile.mkdtemp(prefix='partial-', dir=parent))
    try:
        os.rename(folder, partial)
    except OSError:
        partial.rmdir()
        raise
    shutil.rmtree(partial)
    if record['created_parent'] and not any(parent.iterdir()):
        parent.rmdir()
    return dict(removed='.forkwing/migration',
                changed_since_apply=sorted(n for n in old.keys() | now.keys() if old.get(n) != now.get(n)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    for name in ('plan', 'apply', 'undo'):
        command = commands.add_parser(name)
        command.add_argument('project', type=Path)
        if name == 'apply':
            command.add_argument('digest', help='digest printed by plan')
    args = parser.parse_args()
    try:
        root = args.project.resolve(strict=True)
        if not root.is_dir():
            raise ValueError('project must be a directory')
        result = (scan(root) if args.command == 'plan' else
                  apply(root, args.digest) if args.command == 'apply' else undo(root))
    except (ValueError, OSError, RuntimeError) as error:
        # System errors can quote a path. Report the kind only.
        text = str(error) if type(error) is ValueError else type(error).__name__
        print(json.dumps(dict(error=text)), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
