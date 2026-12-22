"""Install each compared workflow on OpenCode and check what the host really sends.

The frozen inventory comes from captured requests. A match shows that the workflow
was offered to the model. It cannot show that a model followed it.
"""
import hashlib
import json
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
FROZEN = json.loads((ROOT / 'bench/manifests/workflows.json').read_text())
ARMS = tuple(FROZEN)


def tree_digest(folder):
    digest = hashlib.sha256()
    for path in sorted(folder.rglob('*')):
        relative = path.relative_to(folder)
        if {'.git', '__pycache__'} & set(relative.parts):
            continue
        if path.is_symlink():
            digest.update(f'{relative}\0link\0{path.readlink()}\0'.encode())
        elif path.is_file():
            digest.update(f'{relative}\0{hashlib.sha256(path.read_bytes()).hexdigest()}\0'.encode())
    return digest.hexdigest()


def forkwing(project, generic):
    target = project / '.opencode/skills/forkwing'
    shutil.copytree(ROOT / 'skills/forkwing', target, ignore=shutil.ignore_patterns('__pycache__'))
    if generic:
        # Remove everything that adapts to a host or model family.
        for guide in (target / 'references/hosts').iterdir():
            if guide.name != 'generic.md':
                guide.unlink()
        (target / 'profiles/families.json').write_text('{}\n')
        (target / 'profiles/aliases.json').write_text('{"aliases": [], "patterns": []}\n')


def install(arm, home, sources):
    """Install one arm in a disposable home and return its host configuration."""
    if arm in 'DE':
        forkwing(home / 'project', arm == 'D')
    source = FROZEN[arm].get('source')
    if not source:
        return {}
    folder = sources[source['name']]
    if tree_digest(folder / source['package']) != source['digest']:
        raise ValueError('source differs from the pinned release: ' + source['name'])
    target = home / 'plugin'
    shutil.copytree(folder, target, symlinks=True, ignore=shutil.ignore_patterns('.git'))
    return {'plugin': [(target / source['package'] / source['entry']).as_uri()]}


def main_request(requests):
    """Return the first request that offers tools. Title calls offer none."""
    found = next((r for r in requests if r.get('tools')), None)
    if found is None:
        raise ValueError('no request offered tools')
    return found


def text(message):
    content = message.get('content') or ''
    return content if isinstance(content, str) else content[0].get('text', '') if content else ''


def inventory(request):
    system = ''.join(text(m) for m in request['messages'] if m['role'] == 'system')
    tools = {t['function']['name']: t['function'].get('description', '') for t in request['tools']}
    return dict(tools=sorted(tools),
                skills=sorted(re.findall(r'<name>([^</]+)</name>', system)),
                commands=sorted(re.findall(r'<name>/([^<]+)</name>', tools.get('skill', ''))),
                system=system, user=text(next(m for m in request['messages'] if m['role'] == 'user')))


def check(arm, seen):
    """Return the names of the fields that differ from the frozen inventory."""
    frozen = FROZEN[arm]
    wrong = [k for k in ('tools', 'skills', 'commands') if seen[k] != frozen[k]]
    if frozen['review'] and frozen['review'][1] not in seen[frozen['review'][0]]:
        wrong.append('review')
    if frozen['system_marker'] not in seen['system'][:200]:
        wrong.append('system_marker')
    # Markers count only at the start. A task may mention another workflow.
    if frozen['user_marker'] and not seen['user'].startswith(frozen['user_marker']):
        wrong.append('user_marker')
    return wrong
