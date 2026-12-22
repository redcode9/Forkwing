"""Bounded, local-only repository inspection helpers."""
import codecs
import os
import hashlib
import json
import subprocess
import threading
import ntpath
from pathlib import Path

MAX_FILES = 500
MAX_BYTES = 65536
SKIP = {'.git', 'node_modules', 'vendor', '__pycache__', '.venv', 'venv'}


def _root(args):
    p = Path(args.get('root', '.')).resolve(strict=True)
    if not p.is_dir():
        raise ValueError('root must be a directory')
    return p


def _safe(root, name):
    if not isinstance(name, str) or not name or ntpath.splitdrive(name)[0] or name.startswith(('/', '\\')) or '\\' in name:
        raise ValueError('path must be relative')
    parts = name.split('/')
    if any(part in ('', '.', '..') or part.startswith('.') for part in parts):
        raise ValueError('hidden or traversal paths are unavailable')
    p = root
    for part in parts:
        p = p / part
        if p.is_symlink() or getattr(p, 'is_junction', lambda: False)():
            raise ValueError('links are not allowed')
    p = p.resolve(strict=True)
    if not p.is_relative_to(root) or not p.is_file() or _secret(p.name):
        raise ValueError('path is outside scope or unavailable')
    return p


def _text(data):
    if b'\0' in data:
        raise ValueError('binary files are unavailable')
    try:
        return data.decode('utf-8')
    except UnicodeDecodeError as exc:
        raise ValueError('binary or non-UTF-8 files are unavailable') from exc


def _secret(name):
    n = name.lower()
    return n.startswith('.env') or n in {'id_rsa', 'id_ed25519', '.netrc'} or n.endswith(('.pem', '.key', '.p12', '.pfx'))


def scan(args):
    root = _root(args)
    limit = min(MAX_FILES, max(1, int(args.get('limit', 200))))
    files = []
    for base, dirs, names in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in SKIP and not d.startswith('.') and not (Path(base) / d).is_symlink() and not getattr(Path(base) / d, 'is_junction', lambda: False)())
        for name in sorted(names):
            p = Path(base) / name
            if not p.is_symlink() and not _secret(name):
                files.append(p.relative_to(root).as_posix())
                if len(files) > limit:
                    return {'files': files[:limit], 'truncated': True}
    return {'files': files, 'truncated': False}


def repository_map(args):
    result = scan(args)
    result['tests'] = [p for p in result['files'] if any(part in ('test', 'tests', '__tests__') for part in p.split('/')) or Path(p).name.startswith('test_') or '.test.' in p or '.spec.' in p]
    return result


def context(args):
    root = _root(args)
    p = _safe(root, args['path'])
    start = max(1, int(args.get('start', 1)))
    profile = args.get('local_profile', {})
    default = profile.get('read_lines') if isinstance(profile, dict) and profile.get('status') == 'matched' else None
    if type(default) is not int or default not in (20, 40, 80):
        default = 80
    count = min(200, max(1, int(args.get('lines', default))))
    with p.open('rb') as f:
        data = f.read(MAX_BYTES + 1)
    lines = _text(data[:MAX_BYTES]).splitlines()
    return {'path': p.relative_to(root).as_posix(), 'start': start, 'lines': lines[start-1:start-1+count], 'truncated': len(data) > MAX_BYTES or start - 1 + count < len(lines)}


def reusable_hashes(files):
    """Select prior hashes only when omitting the cached content can save bytes."""
    selected = {}
    for item in files:
        name = item["path"]
        if item.get("unchanged") is True:
            # Previously selected and still a hit. Caller retains the original text.
            selected[name] = item["hash"]
            continue
        content = json.dumps(item["content"], ensure_ascii=False).encode()
        key = json.dumps(name, ensure_ascii=False).encode()
        # Charge each entry for a full one-entry hashes object (conservative).
        if len(content) > len(key) + 64 + 18:
            selected[name] = item["hash"]
    return selected


def context_batch(args):
    """Return changed full files, keyed by their current content digest."""
    root = _root(args)
    paths = args.get('paths')
    prior = args.get('hashes', {})
    if not isinstance(paths, list) or len(paths) > MAX_FILES or not isinstance(prior, dict):
        raise ValueError('paths must be a list of at most 500 entries and hashes an object')
    limit = args.get("max_bytes", 262144)
    if type(limit) is not int or not 1 <= limit <= 1048576:
        raise ValueError("invalid batch byte limit")
    used = len(b'{"schema_version":1,"files":[]}\n')
    results = []
    seen = set()
    for name in paths:
        if not isinstance(name, str):
            raise ValueError('path must be a string')
        if name in seen:
            continue
        seen.add(name)
        p = _safe(root, name)
        with p.open('rb') as f:
            data = f.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError('file exceeds context size limit: ' + name)
        content = _text(data)
        digest = hashlib.sha256(data).hexdigest()
        item = {'path': name, 'hash': digest, 'unchanged': prior.get(name) == digest}
        if not item['unchanged']:
            item['content'] = content
        used += len(json.dumps(item, ensure_ascii=False, separators=(",", ":")).encode()) + bool(results)
        if used > limit:
            raise ValueError("batch exceeds byte limit, split requested paths")
        results.append(item)
    if used > limit:
        raise ValueError("batch exceeds byte limit")
    return {'files': results}


def _git(args, command):
    root = _root(args)
    marker = root / '.git'
    if marker.is_symlink():
        raise ValueError("linked metadata is not allowed")
    if marker.is_file():
        # Require the bidirectional pointers created by git worktree add.
        line = marker.read_text().rstrip("\n")
        if not line.startswith("gitdir: "):
            raise ValueError("invalid worktree metadata")
        metadata = (root / line[8:]).resolve(strict=True)
        if metadata.parent.name != "worktrees" or (metadata / "gitdir").is_symlink():
            raise ValueError("unexpected worktree metadata")
        back = (metadata / "gitdir").read_text().rstrip("\n")
        if (metadata / back).resolve(strict=True) != marker:
            raise ValueError("worktree backlink mismatch")
    elif not marker.is_dir():
        raise ValueError("run at a Git repository root")
    env = {'PATH': os.defpath, 'HOME': os.devnull, 'GIT_CONFIG_NOSYSTEM': '1',
           'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_TERMINAL_PROMPT': '0',
           'GIT_OPTIONAL_LOCKS': '0', 'GIT_LITERAL_PATHSPECS': '1', 'LC_ALL': 'C'}
    proc = subprocess.Popen(['git', '-C', str(root), '-c', 'core.quotepath=false',
                             '-c', 'core.fsmonitor=false', *command],
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env)
    expired = threading.Event()
    def timeout():
        expired.set()
        proc.kill()
    timer = threading.Timer(10, timeout)
    timer.start()
    try:
        data = proc.stdout.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            proc.kill()
        code = proc.wait()
        if expired.is_set():
            raise ValueError('git command timed out')
        if code and len(data) <= MAX_BYTES:
            raise ValueError('git command failed')
        return data
    finally:
        timer.cancel()
        proc.stdout.close()
        if proc.poll() is None:
            proc.kill()
            proc.wait()


def changes(args):
    data = _git(args, ['status', '--porcelain=v1', '-z', '--untracked-files=normal'])
    truncated = len(data) > MAX_BYTES
    if truncated:
        data = data[:MAX_BYTES].rsplit(b'\0', 1)[0] + b'\0' if b'\0' in data[:MAX_BYTES] else b''
    entries = data.split(b'\0')
    items = []
    i = 0
    while i < len(entries) and entries[i]:
        entry = entries[i].decode('utf-8', 'replace'); i += 1
        status, path = entry[:2], entry[3:]
        if 'R' in status or 'C' in status:
            if i >= len(entries) or not entries[i]:
                break
            i += 1
        if not _secret(Path(path).name) and not any(part.startswith('.') for part in path.split('/')):
            items.append({'status': status, 'path': path})
    return {'changes': items[:MAX_FILES], 'truncated': len(items) > MAX_FILES or truncated}


def diff(args):
    root = _root(args)
    path = args.get('path')
    if not path:
        raise ValueError('path is required')
    p = _safe(root, path)
    with p.open('rb') as f:
        _text(f.read(MAX_BYTES))
    data = _git(args, ['--no-pager', 'diff', '--no-ext-diff', '--no-textconv', '--no-color', '--', path])
    return {'diff': data[:MAX_BYTES].decode('utf-8', 'replace'), 'truncated': len(data) > MAX_BYTES}


def next_hashes(args):
    """Accept an unmodified previous batch locally, never through an agent prompt."""
    return {"hashes": reusable_hashes(args["files"])}


def python_imports(args):
    """Suggest direct local imports without loading or running project modules."""
    import ast

    name = args['path']
    if not isinstance(name, str) or not name.endswith('.py'):
        raise ValueError('expected a Python source path')
    root = _root(args)
    source = context_batch({'root': root, 'paths': [name]})['files'][0]['content']
    # The source read validated every ancestor, including links and traversal.
    import_root = args.get('import_root', '.')
    root_prefix = ''
    if import_root != '.':
        if (not isinstance(import_root, str) or not name.startswith(import_root + '/')
                or SKIP.intersection(import_root.split('/'))):
            raise ValueError('import_root must be a scannable parent of the source file')
        root_prefix = import_root + '/'
    local_name = name.removeprefix(root_prefix)
    try:
        tree = ast.parse(source)
    except SyntaxError:
        raise ValueError('cannot parse Python source') from None
    inventory = scan(dict(root=root / import_root, limit=MAX_FILES))
    available = set(inventory['files'])
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules = [alias.name.split('.') for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            parts = local_name.split('/')[:-1]
            if node.level > len(parts):
                continue
            base = parts[:len(parts) - node.level + 1] if node.level else []
            if node.module:
                base += node.module.split('.')
            modules = [base] + [base + [alias.name] for alias in node.names]
        else:
            continue
        for parts in modules:
            for i in range(1, len(parts) + 1):
                prefix = '/'.join(parts[:i])
                found.add(prefix + '/__init__.py')
            if parts:
                found.add('/'.join(parts) + '.py')
    paths = sorted(root_prefix + path for path in (found & available) - {local_name})
    return {'paths': paths, 'truncated': inventory['truncated']}


def window(args):
    """Read one bounded UTF-8 excerpt, scoped to a Git worktree and consumer."""
    root = _root(args)
    name, consumer = args["path"], args["consumer"]
    offset, limit = args.get("offset", 0), args.get("limit", MAX_BYTES)
    if (type(offset) is not int or offset < 0 or type(limit) is not int
            or not 4 <= limit <= MAX_BYTES or not isinstance(consumer, str) or not consumer.strip()):
        raise ValueError("invalid window or consumer")
    if offset and "snapshot" not in args:
        raise ValueError("continuation requires original snapshot")
    path = _safe(root, name)

    def snapshot(stat):
        revision = _git(args, ["rev-parse", "HEAD", "--symbolic-full-name", "HEAD"])
        scope = [str(root), name, consumer, stat.st_dev, stat.st_ino, stat.st_size,
                 stat.st_mtime_ns, stat.st_ctime_ns]
        return hashlib.sha256(revision + json.dumps(scope).encode()).hexdigest()

    with path.open("rb") as file:
        stat = os.fstat(file.fileno())
        current = snapshot(stat)
        if args.get("snapshot", current) != current or offset > stat.st_size:
            raise ValueError("stale window, restart from the current file")
        file.seek(offset)
        chunk = file.read(limit)
    if snapshot(_safe(root, name).stat()) != current:
        raise ValueError("file or revision changed during read")
    if b"\0" in chunk:
        raise ValueError("binary files are unavailable")
    decoder = codecs.getincrementaldecoder("utf-8")()
    content = decoder.decode(chunk, final=offset + len(chunk) >= stat.st_size)
    buffered, _ = decoder.getstate()
    if buffered:
        chunk = chunk[:-len(buffered)]
    end = offset + len(chunk)
    key = hashlib.sha256(f"{current}:{offset}:{limit}:".encode() + chunk).hexdigest()
    result = dict(path=name, snapshot=current, key=key, offset=offset,
                  next=end if end < stat.st_size else None, unchanged=args.get("prior") == key)
    if not result["unchanged"]:
        result["content"] = content
    return result


def _locate(args):
    """Find a literal in an explicit, completely readable set of files."""
    root = _root(args)
    paths, literal = args.get('paths'), args.get('literal')
    if (not isinstance(paths, list) or not 1 <= len(paths) <= MAX_FILES
            or not isinstance(literal, str) or not literal or len(literal) > 1024
            or '\n' in literal or '\r' in literal):
        raise ValueError('invalid paths or literal')
    matches = []
    digest = hashlib.sha256(hashlib.sha256(literal.encode()).digest())
    total = hits = 0
    if not all(isinstance(name, str) for name in paths):
        raise ValueError('path must be a string')
    for name in sorted(set(paths)):
        if SKIP.intersection(name.split('/')) or any(ord(ch) < 32 for ch in name):
            raise ValueError('excluded path')
        path = _safe(root, name)
        with path.open('rb') as f:
            data = f.read(MAX_BYTES + 1)
        total += len(data)
        if len(data) > MAX_BYTES or total > 1048576:
            raise ValueError('locate size limit exceeded')
        digest.update(name.encode() + b'\0' + hashlib.sha256(data).digest())
        lines = [i for i, line in enumerate(_text(data).splitlines(), 1) if literal in line]
        hits += len(lines)
        if hits > 1000:
            raise ValueError('too many matches, narrow the search')
        if lines:
            matches.append({'path': name, 'lines': lines})
    return matches, digest.hexdigest()


def locate(args):
    matches, _ = _locate(args)
    return {'matches': matches, 'unique_path': matches[0]['path'] if len(matches) == 1 else None}


def focus(args):
    """Return one bounded read hint, never a grant of write access."""
    matches, key = _locate(args)
    if args.get('previous') == key:
        return {'action': 'stop', 'key': key, 'reason': 'unchanged search'}
    if len(matches) != 1:
        return {'action': 'clarify', 'key': key, 'files': len(matches)}
    match = matches[0]
    name = match['path']
    if not name.isascii() or not all(c.isalnum() or c in '._/-' for c in name):
        return {'action': 'clarify', 'key': key, 'reason': 'inspect filename manually'}
    return {'action': 'read', 'key': key, 'path': name, 'line': match['lines'][0],
            'instructions': f'File: {name}. Read it before editing. Use a targeted edit. '
                            'Keep unrelated code intact. Check the result and report any unrun tests.'}


COMMANDS = {'repository.focus': focus, 'repository.locate': locate, 'repository.window': window, 'repository.python_imports': python_imports, 'repository.next_hashes': next_hashes, 'repository.scan': scan, 'repository.map': repository_map, 'repository.context': context, 'repository.context_batch': context_batch, 'repository.changes': changes, 'repository.diff': diff}
