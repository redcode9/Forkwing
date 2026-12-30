"""Compare ways of working on coding tasks with a local model in OpenCode. No paid calls.

Every way gets the same model server, prompt, tools, limits and an empty prompt cache.
All model calls are counted by the server, workers and failed attempts included.
"""
import argparse
import contextlib
import hashlib
import http.client
import json
from pathlib import Path
import shutil
import time

from bench.common_host import run
from bench.hosted_check import failures, load, sources
from bench.local_pilot import chunks, tool_calls

WAYS = dict(alone='A', superpowers='B', forkwing='E', guided='A')
SAMPLING = dict(top_p=.95, top_k=20, min_p=0)


def ask(port, method, path, body=None):
    link = http.client.HTTPConnection('127.0.0.1', port, timeout=1800)
    link.request(method, path, body, {'Content-Type': 'application/json'})
    answer = link.getresponse()
    return answer.status, answer.getheader('Content-Type'), answer.read()


def stream(port, body):
    """Pass every line on at once, so that a way of working can stop the model."""
    link = http.client.HTTPConnection('127.0.0.1', port, timeout=1800)
    link.request('POST', '/v1/chat/completions', body, {'Content-Type': 'application/json'})
    answer = link.getresponse()

    def lines():
        try:
            yield from answer
        finally:
            link.sock and link.sock.close()
            link.close()
    return answer.status, answer.getheader('Content-Type'), lines()


def forward(port, seed, output, temperature=.6, *, thinking_off=False):
    """Fix the sampling, so that only the way of working differs."""
    def send(request):
        fixed = dict(request, model='local', seed=seed, max_tokens=output, cache_prompt=True,
                     timings_per_token=True, temperature=temperature, **SAMPLING)
        if thinking_off:
            fixed['chat_template_kwargs'] = dict(request.get('chat_template_kwargs') or {}, enable_thinking=False)
        if fixed.get('stream'):
            fixed['stream_options'] = {'include_usage': True}
            return stream(port, json.dumps(fixed))
        return ask(port, 'POST', '/v1/chat/completions', json.dumps(fixed))
    send.probe = lambda path: ask(port, 'GET', path)
    return send


def spent(body):
    """Return new and repeated prompt tokens, answer tokens and seconds of one call."""
    timed = [c['timings'] for c in chunks(body) if isinstance(c, dict) and c.get('timings')]
    if not timed:
        return None
    last = timed[-1]
    return dict(new=last['prompt_n'], cached=last.get('cache_n', 0), answer=last['predicted_n'],
                read_s=last['prompt_ms'] / 1000, write_s=last['predicted_ms'] / 1000)


def summary(row, failed, checks):
    calls = [c for c in row['calls'] if 'request' in c]
    counted = [spent(c['body']) if c.get('status') == 200 else None for c in calls]
    known = [c for c in counted if c]
    names = [name for c in calls for name, _ in tool_calls(c.get('body', b''))]
    total = {k: round(sum(c[k] for c in known), 1) for k in ('new', 'cached', 'answer', 'read_s', 'write_s')}
    return dict(solved=not failed and row['exit'] == 0, failed=failed, checks=len(checks), exit=row['exit'],
                seconds=row['seconds'], calls=len(calls), uncounted=len(calls) - len(known), **total,
                first_prompt=known[0]['new'] + known[0]['cached'] if known else None,
                tools={n: names.count(n) for n in sorted(set(names))}, leftovers=row['leftovers'])


def trial(task, way, rep, args):
    prompt, base, dirty, checks = load(task)
    seed = int(hashlib.sha256(f'{task}:{rep}'.encode()).hexdigest()[:8], 16) % 2**31

    def prepare(project):
        (project.parent / 'bin/python3').symlink_to(args.python)
        for path, text in dirty.items():
            (project / path).write_text(text)
        if way == 'guided':
            folder = project.parent / 'config/opencode/plugins'
            folder.mkdir()
            shutil.copy(args.guide, folder / 'forkwing.js')

    status, _, _ = ask(args.port, 'POST', '/slots/0?action=erase')
    if status != 200:
        raise RuntimeError('the prompt cache could not be emptied')
    return run(WAYS[way], prompt, binary=args.opencode, rg=args.rg, files=base,
               sources={'superpowers': args.superpowers}, host_deps=args.host_deps,
               forward=forward(args.port, seed, args.answer, args.temperature),
               model=dict(limit=dict(context=args.context, output=args.answer)),
               limit=args.calls, timeout=args.seconds, customize=prepare, inspect=sources), checks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('opencode', 'rg', 'superpowers', 'host-deps', 'python', 'guide', 'output'):
        parser.add_argument('--' + name, type=Path, required=name not in ('guide', 'superpowers'))
    parser.add_argument('--port', type=int, default=9955)
    parser.add_argument('--context', type=int, default=32768)
    parser.add_argument('--answer', type=int, default=8192, help='most tokens in one answer')
    parser.add_argument('--calls', type=int, default=80)
    parser.add_argument('--seconds', type=int, default=1200)
    parser.add_argument('--temperature', type=float, default=.6, help='as the makers of the model recommend')
    parser.add_argument('--label', default='', help='name of the model')
    parser.add_argument('runs', nargs='+', help='task:way:repetition')
    args = parser.parse_args()
    args.output.mkdir(mode=0o700, parents=True, exist_ok=True)
    for item in args.runs:
        task, way, rep = item.split(':')
        row, checks = trial(task, way, int(rep), args)
        line = dict(task=task, way=way, rep=int(rep), model=args.label, at=time.strftime('%F %T'),
                    **summary(row, failures(row['result'], checks), checks))
        # The transcript stays outside the published record.
        name = f'{task}-{way}-{rep}-{time.strftime("%H%M%S")}.json'
        (args.output / name).write_text(json.dumps(dict(files=row['result'], calls=[
            dict(c, body=c.get('body', b'').decode(errors='replace')) for c in row['calls']])))
        with (args.output / 'runs.jsonl').open('a') as stream:
            print(json.dumps(line), file=stream)
        print(json.dumps(line), flush=True)


if __name__ == '__main__':
    with contextlib.suppress(KeyboardInterrupt):
        main()
