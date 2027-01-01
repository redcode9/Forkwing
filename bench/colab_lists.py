"""bench/local_lists.py on a fresh Colab T4: colab run --gpu T4 --timeout 0 bench/colab_lists.py LAB_COMMIT PROGRAM_COMMIT MODEL ROUND CASE..."""
import os
from pathlib import Path
import subprocess
import sys

lab, program, use, turn, *only = sys.argv[1:]
work = Path('/content/forkwing-lab')


def sh(*cmd):
    subprocess.run(cmd, check=True)


sh('git', 'clone', '-q', 'https://github.com/redcode9/Forkwing', str(work))
sh('git', '-C', str(work), 'worktree', 'add', '-q', '--detach', '/content/program', program)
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
code = subprocess.call([sys.executable, '-u', '-m', 'bench.local_lists', '--scripts', '/content/program/skills/forkwing/scripts',
                        '--cases', 'bench/fixtures/small-lists-2', '--out', '/content/runs.jsonl', '--use', use, '--round', turn,
                        '--server', str(tools / 'llama-server'), '--model', f'/content/{name}', '--only', *only],
                       stdout=open('/content/out.log', 'w'), stderr=subprocess.STDOUT)
print(Path('/content/out.log').read_text()[-3000:])
for line in Path('/content/runs.jsonl').read_text().splitlines() if Path('/content/runs.jsonl').exists() else ():
    print('ROW', line, flush=True)
sys.exit(code)
