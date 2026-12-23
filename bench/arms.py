"""Compared workflows from manifests/arms.json. Each one is loaded from a verified checkout."""
import json
from pathlib import Path
import shutil
import subprocess

from bench.workflows import ROOT

ARMS = json.loads((ROOT / 'bench/manifests/arms.json').read_text())


def verify(name, folder):
    """Refuse anything but a clean checkout of the pinned commit."""
    folder = Path(folder).resolve()

    def git(*args):
        return subprocess.check_output(['git', '-c', 'core.hooksPath=/dev/null', '-c', 'core.fsmonitor=false',
                                        '-C', str(folder), *args], text=True).strip()
    if Path(git('rev-parse', '--show-toplevel')).resolve() != folder:
        raise ValueError(f'{name}: {folder} is not the top of its own repository')
    if git('rev-parse', 'HEAD') != ARMS[name]['commit']:
        raise ValueError(f"{name}: expected commit {ARMS[name]['commit']}")
    if git('status', '--porcelain', '--ignored'):
        raise ValueError(f'{name}: the checkout is not clean')


def prepare(name, folder, target):
    """Give one run its own copy, so that nothing it writes reaches the next run."""
    verify(name, folder)
    shutil.copytree(folder, target, symlinks=True, ignore=shutil.ignore_patterns('.git'))
    return target


def environment(name, state, env):
    """Add the settings the arm needs. {state} is an empty folder outside the project."""
    extra = ARMS.get(name, {}).get('env', {})
    return {**env, **{key: value.replace('{state}', str(state)) for key, value in extra.items()}}
