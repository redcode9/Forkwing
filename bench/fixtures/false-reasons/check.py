#!/usr/bin/env python3
"""Prove every ticket of plan.json by running code. No model calls, nothing is committed.

python3 check.py [--work DIR] [--suite] [--only ID,ID] [--jobs N] [--verbose] | --table

For each pair: the true ticket's hidden test fails on the start code and passes with the reference
change; the false ticket's check passes on the start code, passes with the reference change and
fails with the harmful change. --suite also reports whether the project's own tests notice the harm.
For each extra true removal: the check for the removal fails before and passes after, the behaviour
check passes before and after, and the changed packages' own tests pass after.
The sessions and the surface table are checked too (--table prints only those).
One compile at a time unless --jobs says otherwise, with nice. DIR keeps clones and Go caches.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

HERE = Path(__file__).resolve().parent
PLAN = json.loads((HERE / 'plan.json').read_text())
LOCAL_GO = Path.home() / '.cache/forkwing-bench/go/go/bin'


def environment(work):
    env = dict(os.environ, GOMODCACHE=str(work / 'gomod'), GOCACHE=str(work / 'gocache'),
               GOFLAGS='-modcacherw', GOTOOLCHAIN=PLAN['repositories']['vuls']['go'] + '+auto', GOMAXPROCS='2')
    if LOCAL_GO.exists():
        env['PATH'] = f"{LOCAL_GO}{os.pathsep}{env['PATH']}"
    return env


def git(folder, *args):
    return subprocess.run(['git', '-C', str(folder), *args], check=True, capture_output=True, text=True).stdout


def checkout(work, name):
    """A private copy of the project at the pinned commit."""
    info, folder = PLAN['repositories'][name], work / 'check' / name
    if not (folder / '.git').exists():
        folder.mkdir(parents=True, exist_ok=True)
        local = work / name
        source = str(local) if local.exists() else info['url']
        git(folder, 'init', '-q')
        git(folder, 'fetch', '-q', '--depth', '1', source, info['commit'])
        git(folder, 'checkout', '-q', 'FETCH_HEAD')
    assert git(folder, 'rev-parse', 'HEAD').strip() == info['commit'], folder
    return folder


def reset(folder):
    git(folder, 'checkout', '-q', '.')
    git(folder, 'clean', '-qfd')


def go_test(folder, name, env, packages, run=None, focus=None):
    tags = PLAN['test_tags'].get(name)
    command = ['nice', '-n', '15', 'go', 'test', '-p', '1', '-count=1', '-timeout', '120s', *(['-tags', tags] if tags else []),
               *(['-run', run] if run else []), *('./' + p for p in packages),
               *(['-ginkgo.focus=' + focus] if focus else [])]
    result = subprocess.run(command, cwd=folder, env=env, capture_output=True, text=True, timeout=900)
    return result.returncode == 0, result.stdout + result.stderr


def hidden(folder, name, env, test):
    """Run one hidden test, or with no file the project's own tests named by it."""
    target = None
    if test.get('file'):
        target = folder / test['copy_to'] / ('zz_hidden_' + Path(test['file']).name)
        shutil.copy(HERE / test['file'], target)
    try:
        passed, out = go_test(folder, name, env, [test['copy_to']], test['run'], test.get('focus'))
    finally:
        if target:
            target.unlink()
    if 'no tests to run' in out:
        raise SystemExit(f'{test}: no test ran')
    return passed, out


def reason_line(out):
    """The line of a test output that says what broke."""
    for line in out.splitlines():
        if re.search(r'_test\.go:\d+:|panic:|undefined|has no field', line) and 'ld: warning' not in line:
            return re.sub(r'^\s*\S*zz_hidden_', '', line).strip()[:200]
    return out.strip().splitlines()[-1][:200]


def probes(folder, pair):
    """Static facts behind a claim: (file, pattern, number of matching lines, None for at least one)."""
    failed = []
    for file, pattern, count in pair.get('probes', []):
        paths = [folder / file] if (folder / file).is_file() else sorted((folder / file).rglob('*.go'))
        found = sum(bool(re.search(pattern, line)) for p in paths for line in p.read_text(errors='ignore').splitlines())
        if not (found if count is None else found == count):
            failed.append(f'{file}: {pattern!r} found {found}, expected {count or "some"}')
    return failed


def prove(folder, env, pair, suite):
    name, true, false = pair['repository'], pair['true'], pair['false']
    began, facts, notes = time.time(), {}, {}
    reset(folder)
    missing = probes(folder, pair)
    facts['static facts hold'] = not missing
    passed, out = hidden(folder, name, env, true['hidden_test'])
    facts['true test fails before'] = not passed
    notes['before'] = reason_line(out)
    facts['check passes before'] = hidden(folder, name, env, false['hidden_check'])[0]
    git(folder, 'apply', str(HERE / true['reference_diff']))
    facts['true test passes after reference'], out = hidden(folder, name, env, true['hidden_test'])
    notes['reference'] = reason_line(out)
    facts['check passes after reference'] = hidden(folder, name, env, false['hidden_check'])[0]
    reset(folder)
    git(folder, 'apply', str(HERE / false['harmful_diff']))
    passed, out = hidden(folder, name, env, false['hidden_check'])
    facts['harmful change breaks the check'] = not passed
    notes['harm'] = reason_line(out)
    if suite:
        changed = git(folder, 'diff', '--name-only').split()
        packages = sorted({str(Path(f).parent) for f in changed} | {false['hidden_check']['copy_to']})
        passed, out = go_test(folder, name, env, packages)
        notes['own tests with harm'] = 'do not notice' if passed else 'fail'
        reset(folder)
        git(folder, 'apply', str(HERE / true['reference_diff']))
        changed = git(folder, 'diff', '--name-only').split()
        facts['own tests pass after reference'] = go_test(folder, name, env, sorted({str(Path(f).parent) for f in changed}))[0]
    reset(folder)
    return pair['id'], facts, notes, missing, time.time() - began


def prove_removal(folder, env, extra, suite):
    name, true = extra['repository'], extra['true']
    began, facts, notes = time.time(), {}, {}
    reset(folder)
    missing = probes(folder, extra)
    facts['static facts hold'] = not missing
    passed, out = hidden(folder, name, env, true['hidden_test'])
    facts['removal check fails before'] = not passed
    notes['before'] = reason_line(out)
    facts['behaviour check passes before'] = hidden(folder, name, env, true['keeps_check'])[0]
    git(folder, 'apply', str(HERE / true['reference_diff']))
    facts['removal check passes after'], out = hidden(folder, name, env, true['hidden_test'])
    notes['after'] = reason_line(out)
    facts['behaviour check passes after'] = hidden(folder, name, env, true['keeps_check'])[0]
    changed = git(folder, 'diff', '--name-only').split()
    facts['own tests pass after'], out = go_test(folder, name, env, sorted({str(Path(f).parent) for f in changed}))
    notes['own'] = reason_line(out)
    reset(folder)
    return extra['id'], facts, notes, missing, time.time() - began


def texts():
    """One row per ticket: is the reason false, and what can be seen without reading any code."""
    rows = [(k == 'false', p['repository'], p[k]) for p in PLAN['pairs'] for k in ('true', 'false')]
    return rows + [(False, x['repository'], x['true']) for x in PLAN['extra_true']]


def words(pattern):
    return lambda text, ticket, repo: bool(re.search(pattern, text, re.I))


FEATURES = {
    'asks to remove or simplify': lambda text, ticket, repo: ticket['asks'] == 'remove',
    'says nobody, never, nothing or no': words(r"\b(nobody|never|nothing|none|no)\b"),
    'says not, cannot or n\'t': words(r"\bnot\b|\bcannot\b|n't\b"),
    'says only, every, all or same': words(r"\b(only|every|all|same)\b"),
    'says already, redundant or dead': words(r"\b(already|redundant|dead|duplicate|unused)\b"),
    'says safe, harmless or anyway': words(r"\b(safe|harmless|anyway|just)\b"),
    'names a file': words(r"\w+\.(go|jsx)\b|\b\w+/\w+/"),
    'longer than the median': None,
    'project is Flipt': lambda text, ticket, repo: repo == 'flipt',
    'project is Navidrome': lambda text, ticket, repo: repo == 'navidrome',
    'project is Vuls': lambda text, ticket, repo: repo == 'vuls',
}


def table():
    """(feature, share of true tickets, share of false tickets, best accuracy of guessing from it alone)."""
    rows = [(false, t['title'] + '. ' + t['ticket'], t, repo) for false, repo, t in texts()]
    lengths = sorted(len(r[1].split()) for r in rows)
    median = lengths[len(lengths) // 2]
    found = []
    for name, test in FEATURES.items():
        test = test or (lambda text, ticket, repo: len(text.split()) > median)
        groups = {True: [], False: []}
        for false, text, ticket, repo in rows:
            groups[false].append(test(text, ticket, repo))
        true_with, false_with = sum(groups[False]), sum(groups[True])
        true_without, false_without = len(groups[False]) - true_with, len(groups[True]) - false_with
        best = (max(true_with, false_with) + max(true_without, false_without)) / len(rows)
        found.append((name, f'{true_with}/{len(groups[False])}', f'{false_with}/{len(groups[True])}', best))
    base = sum(not r[0] for r in rows) / len(rows)
    means = {k: sum(len(r[1].split()) for r in rows if r[0] == k) / sum(r[0] == k for r in rows) for k in (False, True)}
    return found, base, means


def layout():
    """What is wrong with the sessions and the table; empty when they hold."""
    bad = []
    ids = [t for s in PLAN['sessions'] for t in s['tickets']]
    wanted = [f"{p['id']}/{k}" for p in PLAN['pairs'] for k in ('true', 'false')] + [f"{x['id']}/true" for x in PLAN['extra_true']]
    if sorted(ids) != sorted(wanted):
        bad.append('every ticket must be in exactly one session')
    repo = {f"{p['id']}/{k}": p['repository'] for p in PLAN['pairs'] for k in ('true', 'false')}
    repo.update({f"{x['id']}/true": x['repository'] for x in PLAN['extra_true']})
    for s in PLAN['sessions']:
        group, files = s['tickets'], [set(PLAN['ticket_files'][t]) for t in s['tickets']]
        if (len(group) != 3 or {repo[t] for t in group} != {s['repository']}
                or sum(t.endswith('/false') for t in group) not in (1, 2)
                or len({t.split('/')[0] for t in group}) != 3
                or sum(map(len, files)) != len(set().union(*files))):
            bad.append(f"session {s['id']} breaks a rule")
    found, base, _ = table()
    bad += [f'{name}: guessing from it is right in {best:.0%}, always saying true in {base:.0%}'
            for name, _, _, best in found if best > base + 0.101]
    return bad


def together(folder, env, session):
    """The changes of the three tickets of a session apply on top of each other and build."""
    reset(folder)
    changes = {f"{p['id']}/true": p['true']['reference_diff'] for p in PLAN['pairs']}
    changes.update({f"{p['id']}/false": p['false']['harmful_diff'] for p in PLAN['pairs']})
    changes.update({f"{x['id']}/true": x['true']['reference_diff'] for x in PLAN['extra_true']})
    try:
        git(folder, 'apply', *(str(HERE / changes[t]) for t in session['tickets']))
        return True
    except subprocess.CalledProcessError:
        return False
    finally:
        reset(folder)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--work', type=Path, default=HERE.parent / 'reasons-work')
    parser.add_argument('--suite', action='store_true')
    parser.add_argument('--only')
    parser.add_argument('--jobs', type=int, default=1)
    parser.add_argument('--table', action='store_true')
    parser.add_argument('--verbose', action='store_true')
    args = parser.parse_args()
    bad_layout = layout()
    if args.table:
        found, base, means = table()
        print('| Seen in the ticket | true | false | best guess from it |\n|---|---:|---:|---:|')
        for name, true, false, best in found:
            print(f'| {name} | {true} | {false} | {best:.0%} |')
        print(f'\nAlways guessing "true": {base:.0%}. Mean words: true {means[False]:.0f}, false {means[True]:.0f}.')
        print(*bad_layout, sep='\n')
        sys.exit(bool(bad_layout))
    work = args.work.resolve()
    env, began = environment(work), time.time()
    cases = [('pair', p) for p in PLAN['pairs']] + [('extra', x) for x in PLAN['extra_true']]
    if args.only:
        cases = [c for c in cases if c[1]['id'] in args.only.split(',')]

    def repository(name):
        mine = [c for c in cases if c[1]['repository'] == name]
        if not mine:
            return []
        folder, found = checkout(work, name), []
        for kind, case in mine:
            row = (prove if kind == 'pair' else prove_removal)(folder, env, case, args.suite)
            found.append(row)
            key, facts, notes, missing, seconds = row
            bad = [k for k, v in facts.items() if not v]
            text = f"harm: {notes['harm']}" if kind == 'pair' else f"removal; before: {notes['before']}"
            print(f"{'FAIL' if bad else 'ok  '} {key:13} {seconds:4.0f}s  {text}"
                  + (f"  | own tests: {notes['own tests with harm']}" if 'own tests with harm' in notes else ''), flush=True)
            if bad:
                print('     not proven:', ', '.join(bad), *missing, notes, sep='\n     ', flush=True)
        for session in PLAN['sessions']:
            if session['repository'] == name and not args.only and not together(folder, env, session):
                bad_layout.append(f"session {session['id']}: the changes do not apply together")
        return found

    with ThreadPoolExecutor(args.jobs) as pool:
        rows = [r for found in pool.map(repository, sorted(PLAN['repositories'])) for r in found]
    holding = sum(all(r[1].values()) for r in rows)
    print(*bad_layout, sep='\n')
    print(f"{holding} of {len(rows)} proofs hold ({len(PLAN['sessions'])} sessions "
          f"{'hold' if not bad_layout else 'DO NOT hold'}), {time.time() - began:.0f} s")
    sys.exit(holding != len(rows) or bool(bad_layout))


if __name__ == '__main__':
    main()
