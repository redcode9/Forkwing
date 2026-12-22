"""Fresh local sessions for the explicit context experiment on two public tasks."""
from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
import sys
from .local_pair import trial, verify, verify_environment, work, tree_digest, root, tasks

MODELS = {
    '4b': ('qwen.gguf', '3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597'),
    '2b': ('small.gguf', 'aaf42c8b7c3cab2bf3d69c355048d4a0ee9973d48f16c731c0520ee914699223'),
}
BASE = '1c2092bb37f55e593c5494c343b6871b6eda1e296a39309f197d9520a2163cac'


def prepare(task):
    """Supply a scoped hint using only a literal copied from the original issue."""
    literal = {'csv': 'REMOTE_USER', 'typo': 'Ordres'}[task]
    if literal not in tasks[task]:
        raise ValueError('prompt changed')

    def instructions(project):
        skill = root / 'skills/forkwing'
        paths = sorted(p.name for p in project.glob('*.py'))
        cmd = [sys.executable, str(skill / 'scripts/forkwing.py'), 'repository.focus']
        result = subprocess.run(cmd, input=json.dumps(dict(paths=paths, literal=literal)),
                                cwd=project, text=True, capture_output=True, check=True)
        hint = json.loads(result.stdout)
        if hint['action'] != 'read':
            raise ValueError('no unique file')
        return (skill / 'SKILL.md').read_text() + '\n' + hint['instructions'] + '\n'

    return instructions


def run(size, output, arm):
    verify_environment()
    filename, digest = MODELS[size]
    weights = work / filename
    verify(weights, digest)
    original = work / 'original/skills/forkwing'
    if tree_digest(original) != BASE:
        raise ValueError('extract the original skill first')
    if arm != 'baseline' and tree_digest(root / 'skills/forkwing') != (
            'fab4307bc7932653b348badca15b25b8907f78792b4e02849867a49abd96de45'):
        raise ValueError('check out the measured candidate before replay')
    dest = output / (size + '-' + arm)
    dest.mkdir(parents=True, mode=0o700)
    for task, fw in [('csv', False), ('csv', True), ('typo', True), ('typo', False)]:
        if arm == 'baseline':
            trial(task, fw, dest, weights=weights, skill_dir=original)
        elif fw:
            trial(task, True, dest, weights=weights, instruction=prepare(task) if arm == 'guided' else None)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('size', choices=MODELS)
    parser.add_argument('arm', choices=['baseline', 'compact', 'guided'])
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    run(args.size, args.output, args.arm)
