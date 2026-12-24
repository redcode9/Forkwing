"""Turn tickets of SWE-bench Pro into tasks for backlog_check, each checked alone with its tests. No model runs.

A ticket stays when its listed failing tests fail on the old code and pass with the reference fix, twice.
python3.11 -m bench.backlog_tasks --rows ROWS --clones CLONES --venvs VENVS --used MANIFEST... --output TASKS
"""
import argparse
import json
import subprocess
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from bench.real_bugs import export, put_tests, run_tests
from bench.shared_check import apply, changed_by, index, prompt, sha, test_files


def junit(name):
    """'a/test_b.py::Case::test_c[x::y]' as the test report writes it."""
    head, bracket, rest = name.partition('[')
    path, *classes, test = head.split('::')
    return '.'.join([path.removesuffix('.py').replace('/', '.'), *classes]) + '::' + test + bracket + rest


def tests_tree(repo, row):
    """The old code with the published tests, as a Git tree. Its id depends on nothing but the content."""
    def steps(call):
        return call('apply', '--cached', '--whitespace=nowarn', '-', text=row['test_patch'].rstrip('\n') + '\n').returncode
    return index(repo, row['base_commit'], steps)


def check(row, clones, venvs):
    """The task, or the reason why the ticket is left out."""
    project = row['repo'].split('/')[1]
    repo, python = clones / project, venvs / project / 'bin/python'
    if subprocess.run(['git', '-C', str(repo), 'cat-file', '-e', row['base_commit']], capture_output=True).returncode:
        return 'its old code is not in the clone'
    failing, passing = (sorted(set(map(junit, json.loads(row[k])))) for k in ('fail_to_pass', 'pass_to_pass'))
    if any(n.count('[') != n.count(']') for n in failing):
        return 'the published name of a test is cut off'
    tree, failed = tests_tree(repo, row)
    if failed:
        return 'its tests do not apply'
    fixed_tree, lost = index(repo, row['base_commit'], lambda call: [] if apply(call, row) else [row])
    if lost:
        return 'its reference fix does not apply'
    tests = [t for t in test_files(row) if subprocess.run(['git', '-C', str(repo), 'cat-file', '-e', f'{tree}:{t}'],
                                                          capture_output=True).returncode == 0]
    files = sorted({p for p in changed_by(row['test_patch']) if subprocess.run(
        ['git', '-C', str(repo), 'cat-file', '-e', f'{tree}:{p}'], capture_output=True).returncode == 0} | set(tests))
    kept = None
    for _ in range(2):
        with tempfile.TemporaryDirectory(prefix='fw-tasks-') as name:
            old, new = Path(name) / 'old', Path(name) / 'new'
            export(repo, row['base_commit'], old)
            export(repo, fixed_tree, new)
            for target in (old, new):
                put_tests(repo, tree, files, target)
            before, after = run_tests(old, tests, python), run_tests(new, tests, python)
        if not after:
            return 'its tests do not run here'
        if any(after.get(n) != 'passed' for n in failing):
            return 'a listed test does not pass with the reference fix'
        if any(before.get(n) == 'passed' for n in failing):
            return 'a listed test passes on the old code'
        good = {n for n in passing if after.get(n) == 'passed'}
        kept = good if kept is None else kept & good
    text = prompt(row)
    return dict(id=row['instance_id'].split('__')[1][:24], project=project, instance=row['instance_id'], base=row['base_commit'],
                fix=tree, reference=fixed_tree, tests=tests, files=files, sources=[p for p in changed_by(row['patch']) if p not in files],
                fixed=failing, kept=sorted(kept), prompt=text, prompt_sha256=sha(text))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ('rows', 'clones', 'venvs', 'output'):
        parser.add_argument(f'--{name}', type=Path, required=True)
    parser.add_argument('--used', type=Path, nargs='+', required=True, help='files that name tickets of earlier checks')
    parser.add_argument('--projects', nargs='+', default=['openlibrary', 'qutebrowser'])
    args = parser.parse_args()
    used = ''.join(p.read_text() for p in args.used)
    rows = [r for r in json.loads(args.rows.read_text())
            if r['repo'].split('/')[1] in args.projects and r['instance_id'] not in used]
    with ThreadPoolExecutor(4) as pool:
        found = list(pool.map(lambda r: check(r, args.clones.resolve(), args.venvs.absolute()), rows))
    tasks, reasons = [f for f in found if isinstance(f, dict)], Counter()
    for row, result in zip(rows, found):
        reasons[row['repo'].split('/')[1], 'kept' if isinstance(result, dict) else result] += 1
    args.output.write_text(json.dumps(tasks, indent=1) + '\n')
    for key, count in sorted(reasons.items()):
        print(count, *key)
    print(len({t['id'] for t in tasks}), 'different ids')


if __name__ == '__main__':
    main()
