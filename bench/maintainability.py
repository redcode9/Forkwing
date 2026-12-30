"""Measure finished trees or replay saved changes. Never run candidate code."""
import argparse
from collections import Counter
import difflib
import functools
import json
from pathlib import Path
import random
import re
import subprocess

from bench.quality import of_project, sections

SOURCE = {'.py', '.js', '.jsx', '.ts', '.tsx', '.go', '.html', '.css', '.mjs', '.cjs', '.pl', '.pm', '.t'}
TEST = re.compile(r'(^|/)(__tests__|tests?|spec)/|(^|[./_-])test(s)?[._-]|\.spec\.|\.t$', re.I)
CHECKS = {
    'dead': r'^(?:if|while)\s*\(?\s*(?:False|false|0)\s*\)?\s*[:{]',
    'risk': r'\b(?:execute(?:many)?|query)\(\s*(?:f["\x27]|`.*\$\{|["\x27].*["\x27]\s*[+%])|\b(?:eval|os\.system)\(\s*[a-zA-Z_]',
    'weak': r'^(?:assert\s+(?:True|1)|(?:self\.)?assertTrue\(True\)|assert\(true\))\s*;?$',
}


def files(root):
    if not root.is_dir():
        raise ValueError('missing tree')
    return {p.relative_to(root).as_posix(): p for p in root.rglob('*')
            if p.suffix in SOURCE and not p.is_symlink() and p.is_file()}


def unified(name, left, right):
    # Anchor equal ends so repeated lines cannot shift a small edit.
    a, b = left.copy(), right.copy()
    for i in range(min(len(a), len(b))):
        if a[i] != b[i]:
            break
        a[i] = b[i] = i
    for i in range(1, min(len(a), len(b)) + 1):
        if a[-i] != b[-i] or isinstance(a[-i], int):
            break
        a[-i] = b[-i] = -i

    def span(start, end):
        return f'{start + int(end > start)},{end - start}'

    for n, group in enumerate(difflib.SequenceMatcher(None, a, b, autojunk=False).get_grouped_opcodes()):
        if not n:
            yield '--- a/' + name
            yield '+++ b/' + name
        yield f'@@ -{span(group[0][1], group[-1][2])} +{span(group[0][3], group[-1][4])} @@'
        for tag, i, j, k, end in group:
            if tag != 'insert':
                prefix = ' ' if tag == 'equal' else '-'
                yield from (prefix + line for line in left[i:j])
            if tag in ('insert', 'replace'):
                yield from ('+' + line for line in right[k:end])


def diff(before, after):
    """Use relative paths so that review packets do not name a run."""
    old, new = files(before) if before else {}, files(after)
    for name in sorted(old.keys() | new.keys()):
        a, b = [tree[name].read_bytes() if name in tree else b'' for tree in (old, new)]
        if a == b:
            continue
        if b'\0' in a + b:
            yield dict(path=name, binary=True)
            continue
        left, right = [data.decode(errors='replace').splitlines() for data in (a, b)]
        lines = unified(name, left, right)
        yield dict(path=name, binary=False, text='\n'.join(lines) + '\n')


def metrics(parts):
    counts = Counter()
    blocks = Counter()
    for part in parts:
        name = part['path']
        if part['binary'] or Path(name).suffix not in SOURCE:
            counts['other'] += 1
            continue
        test = bool(TEST.search(name))
        block = []
        hunk = False
        for line in part['text'].splitlines():
            if line.startswith('@@ '):
                hunk = True
                block.clear()
                continue
            if not hunk or not line.startswith(('+', '-')):
                block.clear()
                continue
            added = line[0] == '+'
            s = line[1:].strip()
            counts['tests' if test else 'lines'] += int(added or not test)
            if not test and re.match(r'^(if|elif|for|while|except|case|catch)\b', s):
                counts['branches'] += 1 if added else -1
            if not added:
                block.clear()
                continue
            if not s or s.startswith(('#', '//', '/*', '*', '<!--')):
                continue
            for key, pattern in CHECKS.items():
                if test == (key == 'weak') and re.search(pattern, s):
                    counts[key] += 1
            if not test:
                block.append(s)
                if len(block) >= 5:
                    blocks[tuple(block[-5:])] += 1
    counts['duplicate'] = sum(n - 1 for n in blocks.values())
    return {key: counts[key] for key in 'lines tests branches duplicate dead risk weak other'.split()}


def score(parts, reference=None, trials=None):
    row = metrics(parts)
    row['reference'] = metrics(reference)['lines'] if reference is not None else None
    row['mutation'] = None
    if trials:
        # Each pair comes from the same tests on the reference and one faulty copy.
        outcomes = Counter()
        for clean, faulty in trials:
            if clean == 'pass' and faulty in ('pass', 'assertion'):
                outcomes['killed' if faulty == 'assertion' else 'survived'] += 1
            else:
                outcomes['invalid'] += 1
        row['mutation'] = dict(outcomes)
    return row


@functools.lru_cache(maxsize=256)
def reference(repo, base, fixed):
    patch = subprocess.check_output(['git', '-C', repo, 'diff', '--no-ext-diff', '--no-textconv',
                                     base, fixed]).decode(errors='replace')
    return sections(patch)


def match_tasks(tasks, manifest):
    index = {(t['instance'], t['base']): t for t in tasks}
    return {t['id']: index[key] for t in manifest
            if (key := (t['instance'], t['base'])) in index}


def archive(data):
    tasks = {}
    for number in (4, 5, 6, 9):
        for task in json.loads((data / f'tasks{number}.json').read_text()):
            tasks[task['id']] = task
    for study in ('public final first small codex open reasons-runs buttons five2 look look2 '
                  'newprog newprog2 newprog3 short short2 showcase typing wish').split():
        lookup = tasks
        if study in ('final', 'codex'):
            manifest = Path(__file__).with_name('manifests') / f'{study}-check.json'
            lookup = match_tasks(tasks.values(), json.loads(manifest.read_text())['tasks'])
        root = data / study / 'private'
        folders = [root, root / 'cut-off', root / 'broken', root / 'ten', root.parent / 'cut-by-limit']
        for folder in folders:
            if folder.is_dir() and not (folder / 'runs.jsonl').is_file() and folder != root:
                for tree in sorted(folder.glob('*/final')):
                    yield dict(study=study + '/' + folder.name, run=tree.parent.name,
                               mode='unlogged', **score(diff(None, tree)))
            elif folder == root or folder.is_dir():
                label = study if folder == root else study + '/' + folder.name
                yield from replay(folder, label, lookup, data)


def replay(folder, study, tasks, data):
    used = set()
    for row in map(json.loads, (folder / 'runs.jsonl').read_text().splitlines()):
        mode = row.get('mode', 'codex')
        run = row.get('run') or row['case'] + '-' + mode
        info = dict(study=study, run=run, mode=mode)
        if 'case' in row:
            yield {**info, **score(diff(None, folder / run / 'final'))}
            continue
        path = folder / (run + '.diff')
        used.add(path)
        patch = path.read_text(errors='replace')
        tickets = row.get('tickets', {})
        projects = {f'project-{i:02}' for i in range(1, len(tickets) + 1)}
        rest = [s for s in sections(patch) if s['path'].split('/')[0] not in projects]
        if rest or not tickets:
            yield {**info, 'outside': bool(tickets), **score(rest)}
        for i, (ticket, passed) in enumerate(tickets.items(), 1):
            ref = None
            if ticket in tasks:
                t = tasks[ticket]
                ref = reference(data.parent / 'repos' / t['project'].split('/')[-1], t['base'], t['reference'])
            state = row.get('left', {}).get(ticket)
            yield {**info, 'ticket': ticket, 'passed': passed,
                   'clean': not any(state.values()) if state is not None else None,
                   **score(sections(of_project(patch, i)), ref)}
    for path in sorted(set(folder.glob('*.diff')) - used):
        yield dict(study=study, run=str(path.relative_to(folder)), mode='unlogged',
                   **score(sections(path.read_text(errors='replace'))))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path)
    parser.add_argument('--reference', type=Path)
    parser.add_argument('--trials', type=Path)
    parser.add_argument('--blind', type=Path, help='new private directory for anonymous diffs')
    parser.add_argument('trees', type=Path, nargs='*', metavar='TREE')
    args = parser.parse_args()
    if args.archive:
        for row in archive(args.archive):
            print(json.dumps(row))
        return
    if len(args.trees) < 2:
        parser.error('give the original tree and one or more finished trees')
    before, *ways = args.trees
    if len(set(p.name for p in ways)) != len(ways):
        parser.error('use different folder names for each way')
    ref = list(diff(before, args.reference)) if args.reference else None
    trials = json.loads(args.trials.read_text()) if args.trials else {}
    if args.blind:
        args.blind.mkdir(mode=0o700)
        random.SystemRandom().shuffle(ways)
    for i, way in enumerate(ways):
        parts = list(diff(before, way))
        row = score(parts, ref, trials.get(way.name))
        if args.blind:
            row['packet'] = f'{i:04}.diff'
            (args.blind / row['packet']).write_text(''.join(p['text'] for p in parts if not p['binary']))
        print(json.dumps(dict(way=way.name, **row)))


if __name__ == '__main__':
    main()
