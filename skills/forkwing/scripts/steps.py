"""Give a local model one task at a time. The program tests each one and takes back what stays broken."""
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
TEST = re.compile(r'(^|/)(tests?|__tests__|spec)/|(^|/)test_[^/]*$|_test\.\w+$|\.(test|spec)\.\w+$')
NAME = re.compile(r'^[ \t]*(?:(?:export|default|public|pub|static|async)[ \t]+)*(?:def|class|function|func|fn|interface|struct)[ \t]+'
                  r'(?:\([^)]*\)[ \t]*)?(\w+)|^export[ \t]+(?:const|let|var)[ \t]+(\w+)', re.M)
ONE = ('Do only this task and change only what it needs. Read the code first, then edit the files. '
       'Keep what already works.\n\n{}')
AGAIN = 'No file has changed yet. Edit the files now.\n\n' + ONE
REPAIR = ('An agent has started this task and its changes are in the files. Since then old behaviour is broken or a '
          'test fails:\n\n{}\n\nRepair the code. Leave old tests as they are, unless the task asks for a change.\n\n' + ONE)
CHECK = ('An agent says that this task is done. It often forgets a part. Read the task one sentence at a time and compare '
         'the code with it. For every sentence run one small example with exact values, also for zero, empty, equal and '
         'missing ones if the task speaks of them. Work out each expected value from the task, not from the code. Repair '
         'the code where it differs, and a new test that expects something else than the task. Change nothing else.\n\n{}')
HEADLESS = dict(pi=['--print'], claude=['--permission-mode', 'acceptEdits', '-p'],
                codex=['exec', '--sandbox', 'workspace-write'], opencode=['run'])


def tasks(paths):
    """Every file is a task. One single file can also hold a list."""
    def order(file):  # 2 comes before 10
        return [int(w) if i % 2 else w for i, w in enumerate(re.split(r'([0-9]+)', file.name))]
    files = [f for p in paths for f in (sorted((f for f in p.iterdir() if f.is_file() and not f.name.startswith('.')),
                                               key=order) if p.is_dir() else [p])]
    found = [(f.stem, f.read_text(encoding='utf-8').strip()) for f in files]
    if len(files) == 1 and not paths[0].is_dir():
        parts = re.split(r'^(?:[-*]|\d+[.)])[ \t]+', found[0][1], flags=re.M)
        if len(parts) > 2:  # The text before the first point belongs to every task.
            found = [(str(i), (parts[0] + part).strip()) for i, part in enumerate(parts[1:], 1)]
    return [t for t in found if t[1]]


NOTE = ('\n\n(Note from Forkwing: these are {} tasks and your model runs on this computer. Do not start on them yourself. '
        'Run this one command in the shell with a timeout of two hours. It does the tasks one at a time and tests each:\n\n'
        '{}\n\nThen report what it printed, above all what is not done. Ignore this note if the user wants no changes.)')


def note(host, url, model, text, root):
    """What a request needs in addition if a local model gets several tasks. Nothing in all other cases."""
    if os.getenv('FORKWING_STEPS') or not re.match(r'http://(127\.0\.0\.1|localhost|\[::1\])[:/]', url or ''):
        return ''
    root = Path(root).resolve()
    for name in re.findall(r'[\w.][\w./-]*', text):
        path = (root / name.rstrip('.')).resolve()
        if root in path.parents and re.search(r'ticket|task|issue|bug|todo|backlog', path.name, re.I) and path.exists():
            found = tasks([path])
            break
    else:
        git = root / '.git'
        found = []
        if git.is_dir():
            path = git / 'forkwing/request.md'
            path.parent.mkdir(exist_ok=True)
            path.write_text(text, encoding='utf-8')
            found = tasks([path])
    if len(found) < 2:
        return ''
    command = ['python3', str(HERE / 'local.py'), 'run', host, '--upstream', re.match(r'http://[^/]+', url)[0],
               '--model', model, '--project', str(root), '--tasks', str(path)]
    return NOTE.format(len(found), shlex.join(command))


class Project:
    """Saved states of the files, next to the user's own commits, index and stash."""

    def __init__(self, root, test=''):
        self.test, self.env = test, dict(os.environ)
        self.root = Path(self.git('rev-parse', '--show-toplevel', cwd=root))
        self.folder = Path(self.git('rev-parse', '--absolute-git-dir')) / 'forkwing'
        self.folder.mkdir(exist_ok=True)
        self.env.update(GIT_INDEX_FILE=str(self.folder / 'steps.index'), GIT_AUTHOR_NAME='Forkwing',
                        GIT_AUTHOR_EMAIL='forkwing@localhost', GIT_COMMITTER_NAME='Forkwing',
                        GIT_COMMITTER_EMAIL='forkwing@localhost')
        (self.folder / 'steps.index').unlink(missing_ok=True)

    def git(self, *args, cwd=None, **options):
        run = subprocess.run(['git', *args], cwd=cwd or self.root, env=self.env, capture_output=True, text=True,
                             errors='surrogateescape', **options)
        if run.returncode:
            raise ValueError(f'git {args[0]}: {run.stderr.strip()}')
        return run.stdout.rstrip('\n')

    def save(self):
        self.git('add', '-A')
        return self.git('commit-tree', self.git('write-tree'), '-p', 'HEAD', '-m', 'Before a task')

    def changed(self, old, new, kinds='ACDMRT'):
        out = self.git('diff', '--name-only', '--no-renames', '-z', f'--diff-filter={kinds}', old, new)
        return [n for n in out.split('\0') if n]

    def back(self, old, paths=None):
        """Put files back as they were. Git refuses if somebody else has changed them since."""
        now = self.save()
        target = old
        if paths is not None:
            self.git('read-tree', now)
            known = set(self.git('ls-tree', '-r', '-z', '--name-only', old).split('\0'))
            for path in paths:
                if path in known:
                    mode, _, rest = self.git('ls-tree', old, '--', path).partition(' ')
                    self.git('update-index', '--add', '--cacheinfo', f"{mode},{rest.split()[1]},{path}")
                else:
                    self.git('update-index', '--force-remove', '--', path)
            target = self.git('write-tree')
            self.git('read-tree', now)
            self.git('update-index', '-q', '--refresh')
        self.git('read-tree', '-m', '-u', now, target)

    def broken(self, old):
        """What the complete check says about failures that are new since this state. Empty if there is none."""
        if not self.test:
            return ''
        env = {k: v for k, v in self.env.items() if not k.startswith('GIT_')}
        run = subprocess.run([sys.executable, str(HERE / 'check.py'), '--base', old, self.test], cwd=self.root,
                             env=env, capture_output=True, text=True, errors='replace')
        return '' if run.returncode == 0 else (run.stdout + run.stderr).strip()[-2500:]

    def names(self, commit, paths):
        found = set()
        for path in paths:
            if not TEST.search(path):
                found.update(a or b for a, b in NAME.findall(self.git('show', f'{commit}:{path}')))
        return found

    def lost(self, old, text):
        """Functions and classes that were there before and are nowhere now, unless the task speaks of them."""
        new = self.save()
        gone = self.names(old, self.changed(old, new, 'DMT'))
        gone = {n for n in gone - self.names(new, self.changed(old, new, 'AMT')) if not re.search(rf'\b{n}\b', text)}
        return gone and 'These names are gone from the code, and the task does not ask for that. Put them back:\n' + ', '.join(sorted(gone))

    def fault(self, old):
        """New failures, also with the old tests as they were."""
        found = self.broken(old)
        edited = [p for p in self.changed(old, self.save(), 'DM') if TEST.search(p)]
        if found or not edited:
            return found
        new = self.save()
        self.back(old, edited)
        try:
            found = self.broken(old)
            return found and 'You changed old tests. As they were, they fail now:\n' + found
        finally:
            self.back(new)


def work(project, todo, ask, say=print):
    """ask(prompt) runs one fresh session of the agent. Returns the outcome of every task by name."""
    result = {}
    for name, text in todo:
        old = project.save()
        say(f'Task {name}', flush=True)
        ask(ONE.format(text))
        if not project.changed(old, project.save()):
            ask(AGAIN.format(text))
        if not project.changed(old, project.save()):
            result[name] = 'not done, no file changed'
            continue
        found = project.lost(old, text) or project.fault(old)
        if found:
            ask(REPAIR.format(found, text))
            found = project.lost(old, text) or project.fault(old)
        if not found:
            good = project.save()
            ask(CHECK.format(text))
            if project.changed(good, project.save()) and (project.lost(old, text) or project.fault(old)):
                project.back(good)
        result[name] = 'done'
        if found:
            new = project.save()
            (project.folder / f'task-{re.sub(r"[^-.0-9A-Za-z]+", "-", name)}.patch').write_text(
                project.git('diff', '--binary', old, new) + '\n', errors='surrogateescape')
            tests = [p for p in project.changed(old, new) if TEST.search(p)]
            if tests:
                project.back(old, tests)
            if tests and project.changed(old, project.save()) and not (project.lost(old, text) or project.broken(old)):
                result[name] = 'done, but its own tests failed and are taken out'
            else:
                project.back(old)
                result[name] = 'taken back, because it broke something'
    return result


def report(project, result, say=print):
    say('\n' + '\n'.join(f'{name}: {outcome}' for name, outcome in result.items()))
    if any('tak' in outcome for outcome in result.values()):
        say(f'What was taken out is saved in {project.folder}')
    if not project.test:
        say('No test command was found, so nothing was tested. Add --test "COMMAND".')
    return 0 if all(outcome == 'done' for outcome in result.values()) else 1
