"""Opt-in public source and package checks. Never load a plugin or start a model."""
import base64
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


OPENCODE_INTEGRITY = "sha512-VZ7AekXvqh7EOCnhOvJg1w7cOhLLaf6hdAPg3wfpGD6uFK2ixgFhmStaZe9/qQyWP7NUPgmxUIyF7V5qGCxl5g=="


def check_edition(meta, archive):
    """The alias package points at the same commit but has a different entry."""
    if (meta.get("name") != "oh-my-opencode" or meta.get("main") != "./dist/index.js"
            or archive.get("version") != meta.get("version")
            or archive.get("integrity") != OPENCODE_INTEGRITY):
        raise ValueError("unexpected OpenCode edition or archive")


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
                package = 'oh-my-opencode@' + arm['tag'].removeprefix('v')
                observed = run('npm', 'view', package, 'gitHead')
                archive, = json.loads(run('npm', 'pack', '--json', '--ignore-scripts', package))
                tarball = home / archive['filename']
                with tarball.open('rb') as stream:
                    digest = hashlib.file_digest(stream, 'sha512').digest()
                if 'sha512-' + base64.b64encode(digest).decode() != OPENCODE_INTEGRITY:
                    raise ValueError('unexpected OpenCode archive')
                run('npm', 'install', '--ignore-scripts', '--no-audit', '--no-fund',
                    '--prefix', str(dest), str(tarball))
                dest = dest / 'node_modules/oh-my-opencode'
            meta = json.loads((dest/'package.json').read_text())
            if key == 'C':
                check_edition(meta, archive)
            entry = (dest / meta['main']).resolve()
            if (observed != arm['revision'] or 'v'+meta['version'] != arm['tag']
                    or (key == 'B' and meta['name'] != 'superpowers') or not entry.is_relative_to(dest.resolve())
                    or not entry.is_file()):
                raise ValueError('package check failed: ' + repo)
            result[key] = dict(revision=observed, version=meta['version'], entry=meta['main'], package=meta['name'])
        pin = arms['E']['revision']
        result['forkwing'] = dict(pin=pin, checkout=run('git', 'rev-parse', 'HEAD', cwd=ROOT),
                                 skill_matches_pin=not bool(run('git', 'diff', '--name-only', pin,
                                                            '--', 'skills/forkwing', cwd=ROOT))
                                 and not bool(run('git','ls-files','--others','--exclude-standard',
                                                  '--','skills/forkwing',cwd=ROOT)))
    return result


if __name__ == '__main__':
    print(json.dumps(audit(), indent=2))
