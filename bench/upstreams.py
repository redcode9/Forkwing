"""Opt-in public source and package checks. Never load a plugin or start a model."""
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def audit():
    arms = json.loads((ROOT / 'bench/manifests/compare.json').read_text())['arms']
    result = {'activation_verified': False, 'model_turns': 0}
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp)
        env = dict(PATH=os.environ['PATH'], HOME=tmp, GIT_CONFIG_GLOBAL=os.devnull,
                   GIT_CONFIG_NOSYSTEM='1', GIT_TERMINAL_PROMPT='0', npm_config_userconfig=os.devnull)

        def run(*cmd, cwd=home):
            return subprocess.check_output(cmd, cwd=cwd, env=env, timeout=100, text=True).strip()

        for key, repo in [('B', 'obra/superpowers'), ('C', 'code-yeongyu/oh-my-openagent')]:
            arm = arms[key]
            url = f'https://github.com/{repo}.git'
            tag = 'refs/tags/' + arm['tag']
            refs = {ref: pin for pin, ref in (line.split() for line in
                    run('git', 'ls-remote', url, tag, tag+'^{}').splitlines())}
            if refs.get(tag+'^{}', refs.get(tag)) != arm['revision']:
                raise ValueError('release pin mismatch: ' + repo)
            dest = home / key
            if key == 'B':
                run('git', 'clone', '--quiet', '--depth=1', '--branch', arm['tag'],
                    '--single-branch', '--template=', url, key)
                observed = run('git', 'rev-parse', 'HEAD', cwd=dest)
            else:
                package = 'oh-my-openagent@' + arm['tag'].removeprefix('v')
                observed = run('npm', 'view', package, 'gitHead')
                run('npm', 'install', '--ignore-scripts', '--no-audit', '--no-fund',
                    '--prefix', str(dest), package)
                dest = dest / 'node_modules/oh-my-openagent'
            meta = json.loads((dest/'package.json').read_text())
            entry = (dest / meta['main']).resolve()
            if (observed != arm['revision'] or 'v'+meta['version'] != arm['tag']
                    or meta['name'] != repo.split('/')[-1] or not entry.is_relative_to(dest.resolve())
                    or not entry.is_file()):
                raise ValueError('package check failed: ' + repo)
            result[key] = dict(revision=observed, version=meta['version'], entry=meta['main'])
        pin = arms['E']['revision']
        result['forkwing'] = dict(pin=pin, checkout=run('git', 'rev-parse', 'HEAD', cwd=ROOT),
                                 skill_matches_pin=not bool(run('git', 'diff', '--name-only', pin,
                                                            '--', 'skills/forkwing', cwd=ROOT))
                                 and not bool(run('git','ls-files','--others','--exclude-standard',
                                                  '--','skills/forkwing',cwd=ROOT)))
    return result


if __name__ == '__main__':
    print(json.dumps(audit(), indent=2))
