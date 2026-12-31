"""Replay saved Ansible changes on macOS. Run python3.11 -m bench.check_replay."""
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import signal
import subprocess
import sys
import tempfile
import time

from bench.quality import of_project, sections

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = 'skills/forkwing/scripts/check.py'
OLD = '1cc21530441d5330d82cf8ae2c022dd630e84fd1f3c9bee52509141484c06011'
NEW = '0181c2fd8258ca0467777812f1c8794d3dce6f6fb7aef5f775e27c2f3da8b5a5'
CACHE = Path.home() / '.cache/forkwing-bench'
DATA = CACHE / 'data'
OUT = DATA / 'next'
REPO = CACHE / 'repos/ansible'
VENV = CACHE / 'venvs/ansible'
TOOLS = '/Library/Developer/CommandLineTools'
GIT = TOOLS + '/usr/bin/git'
LIMIT = 360  # seconds per session and checker, including copy and patch


def select(rows):
    rows = [r for r in rows if r['study'] in ('public', 'small')]
    key = lambda r: (r['ticket'], r['study'], r['run'])
    broken = sorted((r for r in rows if r['clean'] is False), key=key)
    clean = sorted((r for r in rows if r['clean'] is True), key=key)
    for row in broken:
        other = next((r for r in clean if r['ticket'] == row['ticket']), None)
        if not other:
            raise ValueError('missing clean control')
        clean.remove(other)
        yield row
        yield other


def cases():
    tasks = {t['id']: t for t in json.loads((DATA / 'tasks9.json').read_text())}
    seen = set()
    for row in select(map(json.loads, (OUT / 'debt.jsonl').read_text().splitlines())):
        study, run, ticket = (row[k] for k in ('study', 'run', 'ticket'))
        folder = DATA / study / 'private'
        record = next(r for r in map(json.loads, (folder / 'runs.jsonl').read_text().splitlines()) if r['run'] == run)
        if (not re.fullmatch(r'\d+-[a-z-]+', run) or (study, run) in seen or record['mode'] != row['mode']
                or any(record['left'][ticket].values()) == row['clean'] or record['tickets'][ticket] != row['passed']):
            raise ValueError('inconsistent session')
        seen.add((study, run))
        # The saved run name already includes the mode. Ticket order gives the project number.
        number = list(record['tickets']).index(ticket) + 1
        patch = of_project((folder / (run + '.diff')).read_text(), number)
        tests = [s['path'] for s in sections(patch) if not s['deleted']
                 and re.fullmatch(r'test/units/(.*/)?test_[^/]*\.py', s['path'])]
        if not patch or not tests or not re.fullmatch('[a-f0-9]{40}', tasks[ticket]['base']):
            raise ValueError('missing patch, test or base')
        yield dict(study=study, run=run, ticket=ticket, clean=row['clean'], base=tasks[ticket]['base'],
                   tests=tests, patch_hash=hashlib.sha256(patch.encode()).hexdigest()), patch.encode()
    if len(seen) != 14:
        raise ValueError('expected seven pairs')


def sandbox(work, read):
    runtime = ['/bin', '/sbin', '/usr/bin', '/usr/sbin', '/usr/lib', '/usr/libexec', '/usr/share',
               '/System/Library', TOOLS, '/private/etc/paths', '/private/etc/shells', '/private/etc/localtime',
               '/dev/null', '/dev/random', '/dev/urandom', '/dev/zero', Path(sys.base_prefix).resolve(), VENV,
               (VENV / 'bin/python').resolve().parents[1],
               *('/opt/homebrew/Cellar/' + lib for lib in
                 ('openssl@3', 'libffi', 'xz', 'sqlite', 'readline', 'mpdecimal', 'zstd', 'libyaml'))]
    paths = ' '.join(f'(subpath {json.dumps(str(p))})' for p in [work, *runtime, *read])
    return ('(version 1)(deny default)(deny network*)(allow process-exec process-fork '
            'sysctl-read file-read-metadata ipc-posix*)(allow signal (target same-sandbox))'
            '(allow file-read* (literal "/") (literal "/dev/random") (literal "/dev/urandom"))'
            f'(allow file-read* file-map-executable {paths})'
            f'(allow file-write* (subpath {json.dumps(str(work))}) (literal "/dev/null"))')


def run(work, *args, cwd=None, read=(), data=b'', seconds=30):
    env = dict(HOME=str(work), TMPDIR=str(work), PATH=f'{VENV}/bin:{TOOLS}/usr/bin:/usr/bin:/bin',
               GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL='/dev/null', GIT_NO_LAZY_FETCH='1',
               GIT_CEILING_DIRECTORIES=str(work.parent), PYTHONHASHSEED='0', PYTHONDONTWRITEBYTECODE='1',
               PYTHONPATH='lib:test/lib', LANG='en_US.UTF-8')
    cmd = ['/usr/bin/sandbox-exec', '-p', sandbox(work, read), *args]
    with subprocess.Popen(cmd, cwd=cwd or work, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, start_new_session=True) as proc:
        try:
            out = proc.communicate(data, timeout=max(.01, seconds))[0]
        except subprocess.TimeoutExpired:
            proc.terminate()  # check.py stops its test process groups
            try:
                proc.wait(2)
            except subprocess.TimeoutExpired:
                proc.kill()
            raise
        finally:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
    if proc.returncode and (not cwd or out.startswith(b'sandbox-exec:')):
        raise RuntimeError(f'sandbox or setup failed at {Path(args[0]).name}')
    return proc.returncode, out.decode(errors='replace')


def report(status, text, exhausted=False):
    verdicts = re.findall(r'^(OK|NEW FAIL|OLD FAIL|UNKNOWN|NOT RUN) +\[', text, re.M)
    names = re.findall(r'^    new: (test/units/.*?\.py(?:::.*?)?)(?: - |$)', text, re.M)
    # Keep test identities without saving parameter values or any runner output.
    failures = sorted({hashlib.sha256(n.encode()).hexdigest() for n in names})
    gap = text.startswith('INCOMPLETE ') or 'Result: INCOMPLETE' in text
    incomplete = (gap or status not in (0, 1) or not verdicts or '\nResult: ' not in text or 'NOT RUN' in verdicts
                  or 'UNKNOWN' in verdicts or 'exit 0, test count unknown' in text or 'base run did not work' in text
                  or 'not finished in time' in text or 'were not searched' in text or 'no base copy' in text
                  or 'stopped at the time limit' in text or 'no base:' in text
                  or any(marker in text for marker in ('Related, not run', 'unknown whether new', 'not checked',
                         'failed before for another reason', 'its error was not read', 'failure(s) without a name')))
    counts = re.findall(r'^Related[:,] (ran|not run|not finished in time) \(?(\d+)', text, re.M)
    early = (gap and not text.startswith('PROBLEMS ') and not exhausted
             and status in (1, 3) and 'NEW FAIL' not in verdicts and not failures)
    return dict(status=status, verdicts=verdicts, caught=status == 1 and 'NEW FAIL' in verdicts,
                early_incomplete=early, alarm=status != 0 and not early,
                related={key: int(n) for key, n in counts},
                failures=failures, files=sorted({n.split('::')[0] for n in names}), incomplete=incomplete)


def compare(row):
    a, b = row['old'], row['new']
    return dict(lost=(a['caught'] and not b['caught']) or not set(a['failures']) <= set(b['failures']),
                new_alarm=row['clean'] and ((not a['alarm'] and b['alarm'])
                                            or (b['caught'] and not a['caught'])
                                            or not set(b['failures']) <= set(a['failures'])),
                incomplete=a['incomplete'] or b['incomplete'])


def check(folder, template, script, tests, patch, options=()):
    load = os.getloadavg()
    start = time.monotonic()

    def remaining():
        left = start + LIMIT - time.monotonic()
        if left <= 0:
            raise subprocess.TimeoutExpired('replay', LIMIT)
        return left

    with tempfile.TemporaryDirectory(dir=folder) as name:
        work = Path(name)
        project = work / 'project'
        try:
            run(work, '/bin/cp', '-cR', template, project, read=[template], seconds=remaining())
            run(work, GIT, '-C', project, 'apply', '--whitespace=nowarn', '-', data=patch, seconds=remaining())
            cmd = shlex.join(['python', '-m', 'pytest', '-q', '-p', 'no:cacheprovider', *tests])
            status, text = run(work, sys.executable, '-IB', script, '--serial', *options, cmd,
                               cwd=project, read=[script], seconds=remaining())
        except (subprocess.TimeoutExpired, RuntimeError) as error:
            result = dict(report(None, ''), error=type(error).__name__)
        else:
            result = report(status, text, exhausted=time.monotonic() - start >= LIMIT)
        result['before_cleanup'] = round(time.monotonic() - start, 3)
    return dict(result, seconds=round(time.monotonic() - start, 2), load_start=load, load_end=os.getloadavg())


def full_old(source):
    """The pinned checker predates --full-related. Lift just its two caps."""
    for setting in (b'MOST = 40', b'RELATED = 60'):
        if source.count(setting) != 1:
            raise ValueError('unexpected old checker limits')
        source = source.replace(setting, setting.split()[0] + b' = sys.maxsize')
    return source


def schedule(jobs):
    for row, patch in sorted(jobs, key=lambda job: job[0]['patch_hash']):
        order = ('old', 'new') if int(row['patch_hash'], 16) % 2 == 0 else ('new', 'old')
        yield row, patch, order


def main():
    jobs = list(cases())
    if sys.platform != 'darwin' or not Path('/usr/bin/sandbox-exec').exists():
        raise SystemExit('requires the macOS sandbox')
    with tempfile.TemporaryDirectory(dir=OUT) as name:
        folder = Path(name).resolve()
        probe = folder / 'probe'
        probe.mkdir()
        (folder / 'private').touch()
        run(probe, VENV / 'bin/python', '-IB', '-c', """
import pytest, socket, sys
for attempt in (lambda: open('../private'), lambda: socket.create_connection(('127.0.0.1', 1), 1)):
    try:
        attempt()
    except PermissionError:
        continue
    sys.exit(1)
open('allowed', 'w').close()
""")
        if not (probe / 'allowed').is_file():
            raise SystemExit('sandbox probe failed')
        scripts = {'old': folder / 'old.py', 'new': folder / 'new.py'}
        original = subprocess.check_output(['git', 'show', OLD + ':' + SCRIPT], cwd=ROOT)
        scripts['old'].write_bytes(full_old(original))
        scripts['new'].write_bytes(subprocess.check_output(['git', 'show', NEW + ':' + SCRIPT], cwd=ROOT))
        hashes = {k: hashlib.sha256(p.read_bytes()).hexdigest() for k, p in scripts.items()}
        for base in sorted({r['base'] for r, _ in jobs}):
            template = folder / base
            template.mkdir()
            run(template, GIT, 'init', '-q', '--template=', '--object-format=sha1')
            run(template, GIT, 'fetch', '-q', '--no-tags', '--no-write-fetch-head', '--depth=1', REPO, base, read=[REPO])
            run(template, GIT, 'checkout', '-q', '--detach', base)
        results = []
        with tempfile.NamedTemporaryFile('w', dir=OUT, prefix='check-replay-', suffix='.jsonl', delete=False) as out:
            print(Path(out.name).name, flush=True)
            for row, patch, order in schedule(jobs):
                for side in order:
                    options = ['--full-related'] if side == 'new' else []
                    row[side] = check(folder, folder / row['base'], scripts[side], row['tests'], patch, options)
                row.update(compare(row), scripts=hashes, original_old=hashlib.sha256(original).hexdigest(),
                           order=order, development=True, limit_seconds=LIMIT, cpus=os.cpu_count())
                results.append(row)
                print(json.dumps(row), file=out, flush=True)
                print(row['study'], row['run'], row['ticket'], 'clean' if row['clean'] else 'broken',
                      row['old']['verdicts'], row['new']['verdicts'], compare(row), flush=True)
        for side in scripts:
            print(side, 'caught', sum(r[side]['caught'] for r in results if not r['clean']),
                  'alarms', sum(r[side]['alarm'] for r in results if r['clean']),
                  'early incomplete on clean', sum(r[side]['early_incomplete'] for r in results if r['clean']),
                  'incomplete overall', sum(r[side]['incomplete'] for r in results))
        return int(any(any(compare(row).values()) for row in results))


if __name__ == '__main__':
    sys.exit(main())
