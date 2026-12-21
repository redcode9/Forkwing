"""Run offline synthetic project checks against clean Git revisions."""
import json
import shutil
import os
from pathlib import Path
import subprocess
import tempfile
import venv

ROOT = Path(__file__).resolve().parent


def run():
    results = []
    with tempfile.TemporaryDirectory(prefix='forkwing-lab-') as tmp:
        home = Path(tmp)
        venv.create(home / 'venv', with_pip=False)
        python = home / 'venv/bin/python'
        node = shutil.which('node')
        if not node:
            raise RuntimeError('Node 22.18 or newer is required on PATH')
        version = subprocess.run([node, '--version'], capture_output=True, text=True, check=True).stdout.strip().lstrip('v')
        if tuple(map(int, version.split('.')[:2])) < (22, 18):
            raise RuntimeError('Node 22.18 or newer is required on PATH')
        env = dict(PATH=os.environ.get('PATH', os.defpath), LAB_NODE=node, HOME=str(home),
                   GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull,
                   GIT_AUTHOR_NAME='Lab', GIT_AUTHOR_EMAIL='lab@example.invalid',
                   GIT_COMMITTER_NAME='Lab', GIT_COMMITTER_EMAIL='lab@example.invalid',
                   GIT_AUTHOR_DATE='2001-01-01T00:00:00Z', GIT_COMMITTER_DATE='2001-01-01T00:00:00Z',
                   PYTHONDONTWRITEBYTECODE='1')
        for spec_path in sorted((ROOT / 'projects').glob('*.json')):
            spec = json.loads(spec_path.read_text())
            repo = home / spec_path.stem
            repo.mkdir()
            for name, content in spec['base'].items():
                path = repo / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content)
            def git(*args):
                return subprocess.run(['git', *args], cwd=repo, env=env, check=True, capture_output=True, text=True)
            git('init', '-q', '--template=')
            git('add', '.')
            git('commit', '-qm', 'base')
            commit = git('rev-parse', 'HEAD').stdout.strip()
            evaluator = home / (spec_path.stem + '_test.py')
            evaluator.write_text(spec['evaluator'])
            def evaluate():
                return subprocess.run([str(python), '-I', str(evaluator), str(repo)], cwd=home,
                                      env=env, capture_output=True, text=True, timeout=15)
            base = evaluate()
            for name, content in spec['reference'].items():
                (repo / name).write_text(content)
            reference = evaluate()
            if base.returncode == 0 or 'AssertionError' not in base.stderr or reference.returncode != 0:
                raise RuntimeError(f'{spec_path.stem}: invalid fixture; base={base.returncode}, reference={reference.returncode}\n{reference.stderr}')
            results.append({'project': spec_path.stem, 'base': 'failed', 'reference': 'passed', 'base_commit': commit})
    output = Path('out/lab.json')
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps({'synthetic': True, 'results': results}, indent=2) + '\n')
    print(f'{len(results)} projects validated; {output}')


if __name__ == '__main__':
    run()
