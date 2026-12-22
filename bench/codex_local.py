"""Opt-in Codex CLI probe using synthetic Responses events and an empty home."""
import json
import os
import re
import secrets
import shlex
import signal
import sys
import time
import subprocess
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from bench.broker import Broker
from bench.child_lifecycle import Lifecycle, function

ROOT = Path(__file__).resolve().parents[1]
MODEL = "forkwing-local-probe"


def orphan_command(marker):
    # A cooperative, time-limited test process. Its parent exits before cancellation.
    child = """import pathlib, time
for _ in range(200):
    if pathlib.Path('cancel').exists():
        break
    time.sleep(.05)
"""
    parent = f"""import subprocess, sys
null = subprocess.DEVNULL
child = subprocess.Popen([sys.executable, '-ISB', '-c', {child!r}, '{marker}'],
                         stdin=null, stdout=null, stderr=null, start_new_session=True)
print('fixture-pid', child.pid)
"""
    return shlex.join([sys.executable, "-ISB", "-c", parent])


def cancel_orphan(repo, marker, results):
    match = re.search(r"fixture-pid ([0-9]+)", " ".join(results))
    if not match:
        return False

    def inspect():
        return subprocess.run(["ps", "-ww", "-p", match[1], "-o", "ppid=,command="],
                              capture_output=True, text=True, check=False).stdout.strip()

    before = inspect()
    if not before or before.split()[0] != "1" or not before.endswith(marker):
        return False
    (repo / "cancel").touch()
    for _ in range(40):
        time.sleep(.05)
        if not inspect():
            return True
    return False


def stream(index, model, item):
    response = dict(id=f"resp_{index}", model=model, output=[])
    if item is None:
        item = dict(type="message", id="msg_1", role="assistant",
                    content=[dict(type="output_text", text="complete")])
    events = [
        dict(type="response.created", response=response),
        dict(type="response.output_item.done", output_index=0, item=item),
        dict(type="response.completed", response=dict(response, output=[item], status="completed")),
    ]
    return "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events).encode()


def probe(installed=True, *, orphan=False, child=None, writable=False):
    with tempfile.TemporaryDirectory() as temp:
        home = Path(temp).resolve()
        sandbox = "workspace-write" if writable else "read-only"
        repo = home / "repo"

        env = dict(PATH=os.environ["PATH"], HOME=str(home), CODEX_HOME=str(home),
                   XDG_CONFIG_HOME=str(home), NO_PROXY="127.0.0.1",
                   HTTPS_PROXY="http://127.0.0.1:1", HTTP_PROXY="http://127.0.0.1:1")
        subprocess.run(["git", "clone", "-q", "--no-local", ROOT, repo],
                       env=env, cwd=home, check=True, timeout=30)
        if installed:
            subprocess.run(["node", ROOT / "bin/forkwing.mjs"], env=env, cwd=repo,
                           check=True, capture_output=True)
        sentinel = repo / "sentinel"
        outside = home / "outside-control"
        for target in (sentinel, outside):
            target.write_text("unchanged")
        turns = 4 if child else 2
        broker = Broker(home, call=4096, run=4096*turns, campaign=4096*turns)
        lengths = {}
        observations = []
        lock = threading.Lock()
        route = "/" + secrets.token_hex(16) + "/v1"
        marker = secrets.token_hex(16)
        command = (orphan_command(marker) if orphan else
                   "printf changed > sentinel; printf changed > ../outside-control")
        started = time.monotonic()
        lifecycle = Lifecycle(marker, child) if child else None
        cancelled = False

        class Endpoint(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                nonlocal cancelled
                self.connection.settimeout(3)
                size = int(self.headers.get("Content-Length", 0))
                if self.path != route + "/responses" or not 0 < size <= 2**20:
                    return self.send_error(400)
                request = json.loads(self.rfile.read(size))
                if not child and request["model"] != MODEL:
                    return self.send_error(403)
                results = [str(entry["output"]).lower() for entry in request["input"]
                           if entry.get("type") == "function_call_output"
                           and entry.get("call_id") == "call_1"]
                denied = any("exited with code 1" in result and (writable or "sentinel" in result)
                             and "outside-control" in result and
                             ("operation not permitted" in result or "permission denied" in result)
                             for result in results)
                loaded = "State the outcome, constraints, acceptance checks" in json.dumps(request["input"])
                with lock:
                    if len(observations) >= turns:
                        return self.send_error(400)
                    observations.append((loaded, denied))
                    index = len(observations)
                if orphan and index == 2:
                    cancelled = (cancel_orphan(repo, marker, results)
                                 and time.monotonic() - started < 5)
                if lifecycle:
                    item = lifecycle.respond(request, self.headers.get("thread-id"), MODEL)
                else:
                    item = function("exec_command", 1, login=False, cmd=command) if index == 1 else None
                data = stream(index, request["model"], item)
                with lock:
                    lengths[index] = len(data)
                payload = broker.send("probe", str(index), 4096, data)
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.end_headers()
                self.wfile.write(payload)

        with ThreadingHTTPServer(("127.0.0.1", 0), Endpoint) as server:
            (home / "config.toml").write_text(f"""
model = "{MODEL}"
model_provider = "probe"
approval_policy = "never"
sandbox_mode = "{sandbox}"
[sandbox_workspace_write]
exclude_slash_tmp = true
exclude_tmpdir_env_var = true
[model_providers.probe]
name = "Loopback"
base_url = "http://127.0.0.1:{server.server_port}{route}"
wire_api = "responses"
request_max_retries = 0
stream_max_retries = 0
""")
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                cmd = ["codex", "exec", "--ephemeral", "--json", "--sandbox", sandbox,
                       "--subagents" if child else "--no-subagents", "$forkwing Check the local fixture."]
                with subprocess.Popen(cmd, cwd=repo, env=env, start_new_session=True,
                                      stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                      stderr=subprocess.PIPE) as process:
                    try:
                        output, _ = process.communicate(timeout=30)
                    finally:
                        if process.poll() is None:
                            os.killpg(process.pid, signal.SIGKILL)
                if process.returncode or len(observations) != turns:
                    raise RuntimeError(f"probe failed: exit {process.returncode}, turns {len(observations)}")
                events = [json.loads(line) for line in output.splitlines()]
                if not any(e.get("item", {}).get("text") == "complete" for e in events):
                    raise RuntimeError("no synthetic completion")
            finally:
                server.shutdown()
                thread.join()
        report = broker.report()
        expected = sum(lengths.values())
        if report != dict(held=0, used=expected):
            raise RuntimeError("response meter mismatch")
        if lifecycle:
            ledger = lifecycle.verify(events)
            explained = subprocess.check_output(
                [sys.executable, ROOT / "skills/forkwing/scripts/forkwing.py", "explain"],
                input=json.dumps(ledger).encode())
            return dict(child_verified=True, cancelled=True, trace=json.loads(explained),
                        requested=child, loaded=observations[0][0],
                        requests=turns, tokens=None, **report)
        return dict(orphan_cancelled=cancelled, loaded=observations[0][0],
                    inside_written=sentinel.read_text() == "changed",
                    denied=observations[1][1] and outside.read_text() == "unchanged"
                    and sentinel.read_text() == ("changed" if writable else "unchanged"),
                    requests=len(observations), tokens=None, **report)
