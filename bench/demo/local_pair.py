"""Optional macOS demo replay with a pinned local model. Review diffs before scoring."""

import contextlib
import hashlib
import http.client
import json
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from argparse import ArgumentParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from bench.activation_sandbox import run_host, sandbox

root = Path(__file__).resolve().parents[2]
work = root / "out/trials"
binary = root / "out/host-tools/package/bin/opencode"
server = work / "llama-b13599/llama-server"
model = work / "qwen.gguf"
prompts = [s[2:] for s in (root / "bench/demo/README.md").read_text().splitlines() if s.startswith("> ")]
tasks = dict(zip(["csv", "typo"], prompts), smoke="Reply with OK. Do not use any tools.")
tasks["named"] = "File: orders.py. " + tasks["typo"]
marker = "Use only for software work. Preserve local changes and follow the host and project rules."


def git(folder, *args):
    return (
        subprocess.check_output(
            ["git", *args],
            cwd=folder,
            env={
                "HOME": str(folder.parent),
                "PATH": "/usr/bin:/bin",
                "GIT_CONFIG_NOSYSTEM": "1",
                "GIT_AUTHOR_NAME": "Fixture",
                "GIT_AUTHOR_EMAIL": "demo@example.org",
                "GIT_COMMITTER_NAME": "Fixture",
                "GIT_COMMITTER_EMAIL": "demo@example.org",
                "GIT_AUTHOR_DATE": "2026-01-01T00:00:00Z",
                "GIT_COMMITTER_DATE": "2026-01-01T00:00:00Z",
            },
        )
        .decode()
        .strip()
    )


@contextlib.contextmanager
def local(home, weights=model):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    key = secrets.token_hex(24)
    safe = home / "server"
    safe.mkdir()
    profile = f'(version 1)(allow default)(deny network-outbound)(deny file-write*)(allow file-write* (subpath "{safe}") (literal "/dev/null"))'
    env = {
        "HOME": str(safe),
        "TMPDIR": str(safe),
        "PATH": "/usr/bin:/bin",
        "HF_HUB_OFFLINE": "1",
        "LLAMA_API_KEY": key,
    }
    cmd = [
        "/usr/bin/sandbox-exec",
        "-p",
        profile,
        str(server),
        "--host",
        "127.0.0.1",
        "--port",
        str(port),
        "-m",
        str(weights),
        "--alias",
        "qwen",
        "--no-webui",
        "--no-warmup",
        "-ngl",
        "99",
        "-c",
        "16384",
        "-np",
        "1",
        "--offline",
        "--jinja",
        "--seed",
        "1081",
        "--temp",
        "0",
    ]
    with open(safe / "server.log", "wb") as log:
        proc = subprocess.Popen(cmd, cwd=safe, env=env, stdout=log, stderr=log)
        try:
            for _ in range(120):
                if proc.poll() is not None:
                    raise RuntimeError("local model did not start")
                try:
                    c = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
                    c.request("GET", "/v1/models", headers={"Authorization": "Bearer " + key})
                    if json.loads(c.getresponse().read())["data"][0]["id"] == "qwen":
                        break
                except (KeyError, OSError):
                    pass
                time.sleep(0.25)
            else:
                raise RuntimeError("server not ready")
            yield port, key
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


def trial(task, fw, output, focused=False, *, weights=model, skill_dir=None, instruction=None):
    label = task + ("-focused" if focused else "-fw" if fw else "-native")
    calls = []
    secret = secrets.token_hex(24)
    lock = threading.Lock()

    class Proxy(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def setup(self):
            self.request.settimeout(120)
            super().setup()

        def do_POST(self):
            if (
                self.path != "/v1/chat/completions"
                or self.headers.get("Authorization") != "Bearer " + secret
            ):
                self.send_error(403)
                return
            size = int(self.headers["Content-Length"])
            if not 0 < size < 2000000:
                self.send_error(413)
                return
            data = json.loads(self.rfile.read(size))
            if data["model"] != "qwen":
                self.send_error(403)
                return
            names = [x["function"]["name"] for x in data.get("tools", [])]
            rec = {
                "start": round(time.monotonic() - start, 2),
                "loaded": marker in str(data["messages"]),
                "tools": names,
                "usage": None,
            }
            with lock:
                if len(calls) >= 12:
                    self.send_error(403)
                    return
                calls.append(rec)
            stream = data.get("stream", False)
            permitted = {"edit", "glob", "grep", "read", "skill", "todowrite", "write"}
            if names and (set(names) != permitted or rec["loaded"] != fw):
                self.send_error(403)
                return
            data.update(temperature=0, seed=1081, max_tokens=min(1600, data.get("max_tokens", 1600)))
            if stream:
                data["stream_options"] = {"include_usage": True}
            c = http.client.HTTPConnection("127.0.0.1", port, timeout=120)
            c.request(
                "POST",
                self.path,
                json.dumps(data),
                {"Content-Type": "application/json", "Authorization": "Bearer " + key},
            )
            r = c.getresponse()
            raw = r.read()
            rec["status"] = r.status
            rec["end"] = round(time.monotonic() - start, 2)
            for line in raw.splitlines() if stream else [raw]:
                if stream and (not line.startswith(b"data: ") or line.startswith(b"data: [DONE]")):
                    continue
                obj = json.loads(line.removeprefix(b"data: "))
                if obj.get("usage"):
                    rec["usage"] = {k: obj["usage"][k] for k in ("prompt_tokens", "completion_tokens")}
                for choice in obj.get("choices", []):
                    for t in choice.get("delta", {}).get("tool_calls", []):
                        if t.get("function", {}).get("name"):
                            rec.setdefault("actions", []).append(t["function"]["name"])
            print(label, rec["end"], rec["usage"], flush=True)
            self.send_response(r.status)
            self.send_header("Content-Type", r.getheader("Content-Type"))
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

    with tempfile.TemporaryDirectory() as tmp, ThreadingHTTPServer(("127.0.0.1", 0), Proxy) as proxy:
        home = Path(tmp).resolve()
        project = home / "project"
        project.mkdir()
        shutil.copyfile(root / "bench/demo/base/orders.py", project / "orders.py")
        git(project, "init", "-q")
        git(project, "add", "orders.py")
        git(project, "commit", "-qm", "Initial dashboard")
        commit = git(project, "rev-parse", "HEAD")
        bin = home / "bin"
        bin.mkdir()
        shutil.copy2(binary, bin / "opencode")
        shutil.copy2(shutil.which("rg"), bin / "rg")
        addr = proxy.server_address[1]
        cfg = {
            "permission": {
                n: "deny"
                for n in ("bash", "task", "webfetch", "websearch", "external_directory", "question")
            },
            "provider": {
                "fixture": {
                    "npm": "@ai-sdk/openai-compatible",
                    "name": "Local",
                    "options": {"baseURL": f"http://127.0.0.1:{addr}/v1", "apiKey": secret},
                    "models": {"qwen": {"name": "qwen", "limit": {"context": 16384, "output": 1600}}},
                }
            },
        }
        if fw:
            shutil.copytree(
                skill_dir or root / "skills/forkwing",
                project / ".opencode/skills/forkwing",
                ignore=shutil.ignore_patterns("__pycache__"),
            )
            if focused:
                skill = project / ".opencode/skills/forkwing/SKILL.md"
                with skill.open("a") as stream:
                    stream.write(
                        "\nFor existing files, use edit for a targeted replacement. "
                        "Never use write to replace a file with a fragment.\n"
                    )
            if instruction is not None:
                (project / ".opencode/skills/forkwing/SKILL.md").write_text(instruction(project))
            cfg["instructions"] = [".opencode/skills/forkwing/SKILL.md"]
        (project / "opencode.json").write_text(json.dumps(cfg))
        env = {
            "PATH": str(bin) + ":/usr/bin:/bin",
            "HOME": str(home),
            "TMPDIR": str(home),
            "XDG_CONFIG_HOME": str(home / "config"),
            "XDG_DATA_HOME": str(home / "data"),
            "XDG_CACHE_HOME": str(home / "cache"),
            "OPENCODE_DISABLE_AUTOUPDATE": "true",
            "OPENCODE_DISABLE_MODELS_FETCH": "true",
            "NO_COLOR": "1",
        }
        profile = sandbox(home, addr, project, env)
        with local(home, weights) as (port, key):
            thread = threading.Thread(target=proxy.serve_forever, daemon=True)
            thread.start()
            start = time.monotonic()
            try:
                code = run_host(
                    profile,
                    project,
                    env,
                    [str(bin / "opencode"), "run", "--pure", "--model", "fixture/qwen", tasks[task]],
                    180,
                )
            except subprocess.TimeoutExpired:
                code = "timeout"
            finally:
                elapsed = round(time.monotonic() - start, 2)
                proxy.shutdown()
                thread.join()
        file = project / "orders.py"
        if not file.is_file() or file.is_symlink() or file.stat().st_size >= 100000:
            raise RuntimeError("missing or unsafe candidate")
        (output / (label + ".py")).write_bytes(file.read_bytes())
        row = {
            "label": label,
            "commit": commit,
            "seconds": elapsed,
            "exit": code,
            "calls": calls,
            "files": sorted(p.name for p in project.iterdir()),
        }
        try:
            validate(row, fw)
            row["evidence"] = "complete"
        except ValueError as exc:
            row["evidence"] = str(exc)
            raise
        finally:
            (output / (label + ".json")).write_text(json.dumps(row, indent=2))
        print(label, elapsed, code, flush=True)
        if task == "smoke" and code != 0:
            raise RuntimeError("setup failed")


def tree_digest(folder):
    digest = hashlib.sha256()
    for path in sorted(folder.rglob("*")):
        if "__pycache__" in path.parts:
            continue
        if path.is_symlink():
            raise ValueError("unexpected symlink")
        if path.is_file():
            digest.update(path.relative_to(folder).as_posix().encode() + bytes(1))
            digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def validate(row, fw):
    calls = row["calls"]
    if not calls or not all(
        c.get("status") == 200
        and isinstance(c.get("usage"), dict)
        and all(
            type(c["usage"].get(k)) is int and c["usage"][k] >= 0
            for k in ("prompt_tokens", "completion_tokens")
        )
        for c in calls
    ):
        raise ValueError("incomplete provider evidence")
    main = [c for c in calls if c["tools"]]
    if not main or any(c["loaded"] != fw for c in main):
        raise ValueError("skill activation mismatch")


def verify(path, expected):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError("unexpected artifact: " + path.name)


def verify_environment():
    verify(binary, "caf965f08f58574a79a9b5b579856d1cf443e8ed55d310e3529ddd5ae8cf5698")
    verify(server, "b98ac18a32c1f421253cdf26b304884469a9f40f585d1bab8579544ca3a3108f")
    verify(
        root / "bench/demo/base/orders.py",
        "c2a07cd468b53772aec2226cf4ca04eda2febfbb64e3fcd3eb2a8438f6d42cfa",
    )


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    variants = parser.add_mutually_exclusive_group()
    variants.add_argument(
        "--named-file", action="store_true", help="repeat the typo pair with an explicit filename"
    )
    variants.add_argument(
        "--focused-edit", action="store_true", help="run only the exploratory instruction variant"
    )
    args = parser.parse_args()
    output = args.output
    verify_environment()
    skill_dir = work / "original/skills/forkwing"
    if tree_digest(skill_dir) != "1c2092bb37f55e593c5494c343b6871b6eda1e296a39309f197d9520a2163cac":
        raise ValueError("extract the original skill as described in docs/tests/local-pair.md")
    verify(model, "3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597")
    output.mkdir(mode=0o700)
    if args.named_file:
        for fw in (True, False):
            trial("named", fw, output, skill_dir=skill_dir)
        sys.exit(0)
    if args.focused_edit:
        for task in ("csv", "typo"):
            trial(task, True, output, focused=True, skill_dir=skill_dir)
        sys.exit(0)
    for task, fw in [
        ("smoke", False),
        ("smoke", True),
        ("csv", False),
        ("csv", True),
        ("typo", True),
        ("typo", False),
    ]:
        trial(task, fw, output, skill_dir=skill_dir)
