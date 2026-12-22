"""Matched synthetic context exchanges; no model calls or quality claims."""
import ast
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'skills/forkwing/scripts'))
from core.repository import context_batch, python_imports, reusable_hashes, window

TASKS = {
    'tiny': {'main.py': 'x=1\n'},
    'dynamic': {
        'main.py': 'import importlib\nmodule = importlib.import_module("plugin")\n',
        'plugin.py': 'def contract():\n    return "required"\n',
    },
    'static': {
        'main.py': 'import helper\nresult = helper.value()\n',
        'helper.py': 'def value():\n    return 42\n',
        'unrelated.txt': 'Unrelated reference material.\n' * 100,
    },
}
CONTRACTS = {'tiny': ('main.py',), 'dynamic': ('main.py', 'plugin.py'),
             'static': ('main.py', 'helper.py')}


def contract_failure(task, content):
    """Independent AST assertions against fixed task requirements; never execute code."""
    try:
        trees = {name: ast.parse(content[name]) for name in CONTRACTS[task]}
        if task == 'tiny':
            value = trees['main.py'].body[0].value
            return int(not isinstance(value, ast.Constant) or value.value != 1)
        target = trees['plugin.py' if task == 'dynamic' else 'helper.py'].body[0]
        expected = 'required' if task == 'dynamic' else 42
        return int(not isinstance(target, ast.FunctionDef) or not isinstance(target.body[0], ast.Return)
                   or not isinstance(target.body[0].value, ast.Constant) or target.body[0].value.value != expected)
    except (KeyError, SyntaxError, IndexError, AttributeError):
        return 1


def run(tokenizer=None):
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for task, files in TASKS.items():
            root = Path(tmp) / task
            root.mkdir()
            for name, content in files.items():
                (root / name).write_text(content)
            subprocess.run(['git', 'init', '-q', str(root)], check=True)
            subprocess.run(['git', '-C', str(root), 'add', '.'], check=True)
            subprocess.run(['git', '-C', str(root), '-c', 'user.name=Test', '-c', 'user.email=test@example.com', 'commit', '-qm', 'fixture'], check=True)
            for method in ('full', 'hashes', 'selective', 'windows', 'dependencies'):
                cache, hashes, keys, selected = {}, {}, {}, {}
                for phase in ('cold', 'warm'):
                    start = time.perf_counter()
                    byte_count = token_count = calls = followups = 0

                    def call(fn, request):
                        nonlocal byte_count, token_count, calls
                        response = fn(dict(root=root, **request))
                        parts = [json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=False) for x in (request, response)]
                        byte_count += sum(len(x.encode()) for x in parts)
                        if tokenizer is not None:
                            token_count += sum(len(tokenizer.encode(x)) for x in parts)
                        calls += 1
                        return response

                    paths = sorted(files)
                    if method == 'dependencies':
                        discovered = call(python_imports, {'path': 'main.py'})
                        paths = sorted(set(['main.py'] + discovered['paths']))
                    if method == 'windows':
                        for path in paths:
                            req = {'path': path, 'consumer': 'study', 'limit': 512}
                            if phase == 'warm':
                                req['prior'] = keys[path]
                            result = call(window, req)
                            keys[path] = result['key']
                            if not result['unchanged']:
                                content = result['content']
                                while result['next'] is not None:
                                    followups += 1
                                    req = {'path': path, 'consumer': 'study', 'limit': 512,
                                           'offset': result['next'], 'snapshot': result['snapshot']}
                                    result = call(window, req)
                                    content += result['content']
                                cache[path] = content
                    else:
                        request = {'paths': paths}
                        if phase == 'warm' and method == 'hashes':
                            request['hashes'] = hashes
                        if phase == 'warm' and method == 'selective' and selected:
                            request['hashes'] = selected
                        result = call(context_batch, request)
                        if method == 'selective' and phase == 'cold':
                            selected = reusable_hashes(result['files'])
                        for item in result['files']:
                            hashes[item['path']] = item['hash']
                            if not item['unchanged']:
                                cache[item['path']] = item['content']
                    missing = [p for p in CONTRACTS[task] if p not in cache]
                    initial_failed = contract_failure(task, cache)
                    for path in missing:
                        followups += 1
                        result = call(context_batch, {'paths': [path]})
                        cache[path] = result['files'][0]['content']
                    failed = contract_failure(task, cache)
                    rows.append(dict(task=task, method=method, phase=phase, calls=calls, followups=followups,
                                     missed_initial=missing, initial_failed_checks=initial_failed,
                                     failed_checks=failed, bytes=byte_count,
                                     tokens=token_count if tokenizer is not None else None,
                                     elapsed_ms=round((time.perf_counter() - start) * 1000, 3)))
    return rows


if __name__ == '__main__':
    import tiktoken
    print(json.dumps(run(tiktoken.get_encoding('o200k_base')), indent=2))
