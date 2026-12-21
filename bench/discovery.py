"""Optional local Codex discovery check. No thread, turn, credentials or model."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading

ROOT = Path(__file__).resolve().parents[1]


def probe():
    with tempfile.TemporaryDirectory(prefix="forkwing-discovery-") as tmp:
        home = Path(tmp).resolve()
        repo = home / "repo"
        config = home / "codex"
        config.mkdir()
        env = dict(PATH=os.environ["PATH"], HOME=str(home), CODEX_HOME=str(config),
                   GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        subprocess.run(["git", "init", "-q", "--template=", repo], env=env, check=True)
        version = subprocess.check_output(["codex", "--version"], env=env, cwd=repo, text=True).strip()
        dest = repo / ".agents/skills/forkwing"
        shutil.copytree(ROOT / "skills/forkwing", dest)
        with subprocess.Popen(["codex", "app-server"], cwd=repo, env=env, text=True,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL) as proc:
            timer = threading.Timer(20, proc.kill)
            timer.start()

            def send(method, params, seq=None):
                req = dict(method=method, params=params)
                if seq is not None:
                    req["id"] = seq
                print(json.dumps(req), file=proc.stdin, flush=True)
                if seq is None:
                    return
                for line in proc.stdout:
                    reply = json.loads(line)
                    if reply.get("id") == seq:
                        if "error" in reply:
                            raise RuntimeError(method + " rejected")
                        return reply["result"]
                raise RuntimeError("no response to " + method)

            try:
                send("initialize", {"clientInfo": {"name": "forkwing_probe", "version": "1.0.0"}}, 1)
                send("initialized", {})
                for seq, expected in ((2, True), (3, False)):
                    if not expected:
                        shutil.rmtree(dest)
                    result = send("skills/list", {"cwds": [str(repo)], "forceReload": True}, seq)
                    group = next(row for row in result["data"] if Path(row["cwd"]).resolve() == repo)
                    matches = [item for item in group["skills"] if item["name"] == "forkwing"]
                    if bool(matches) != expected or (expected and
                            (len(matches) != 1 or not matches[0]["enabled"] or
                             Path(matches[0]["path"]).resolve() != dest/"SKILL.md")):
                        raise RuntimeError("unexpected discovery after install/remove")
            finally:
                timer.cancel()
                proc.kill()
        return dict(schema_version=1, version=version, discovered=True, removed=True, turns=0)


if __name__ == "__main__":
    report = probe()
    (ROOT/"out").mkdir(exist_ok=True)
    (ROOT/"out/discovery.json").write_text(json.dumps(report, indent=2))
    print(report)
