"""One round of bench/one_machine.py on a fresh Colab T4: colab run --gpu T4 --timeout 0 bench/colab_round.py LAB_COMMIT OLD NEW ROUND [small|ornith]"""
import os
from pathlib import Path
import subprocess
import sys

lab, old, new, turn, use = (*sys.argv[1:], 'small')[:5]
work = Path('/content/forkwing-lab')


def sh(*cmd, **options):
    subprocess.run(cmd, check=True, **options)


sh('git', 'clone', '-q', 'https://github.com/redcode9/Forkwing', str(work))
for name, commit in (('old', old), ('new', new)):
    sh('git', '-C', str(work), 'worktree', 'add', '-q', '--detach', f'/content/{name}', commit)
sh('git', '-C', str(work), 'checkout', '-q', '--detach', lab)
os.chdir(work)
sys.path.insert(0, str(work))
from bench.cloud import machine  # noqa: E402

tools = Path('/content/tools')
tools.mkdir()
machine.install(tools, False)
repository, [(name, checksum)] = machine.MODELS[use]
machine.fetch(Path('/content') / name, f'https://huggingface.co/{repository}/resolve/main/{name}', checksum)
print('ready', flush=True)
code = subprocess.call([sys.executable, '-u', '-m', 'bench.one_machine', 'run', '--relay-old', '/content/old', '--relay-new', '/content/new',
                        '--round', turn, '--use', use, '--server', str(tools / 'llama-server'), '--tools', str(tools), '--model', f'/content/{name}',
                        '--out', '/content/runs.jsonl'])
for line in Path('/content/runs.jsonl').read_text().splitlines():
    print('ROW', line, flush=True)
sys.exit(code)
