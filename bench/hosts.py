"""Optional local host checks using a fresh home and no model turns."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def probe(name):
    if not shutil.which(name):
        return {"status": "missing"}
    with tempfile.TemporaryDirectory(prefix="forkwing-host-") as directory:
        home = Path(directory)
        repo = home / "repo"
        env = dict(PATH=os.environ["PATH"], HOME=directory, XDG_CONFIG_HOME=str(home/"config"),
                   XDG_DATA_HOME=str(home/"data"), XDG_CACHE_HOME=str(home/"cache"),
                   CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1", OPENCODE_DISABLE_AUTOUPDATE="true",
                   OPENCODE_DISABLE_MODELS_FETCH="true")
        dest = repo / ("skills" if name == "claude" else ".opencode/skills") / "forkwing"
        shutil.copytree(ROOT/"skills/forkwing", dest, ignore=shutil.ignore_patterns("__pycache__"))

        def call(*args):
            return subprocess.run([name, *args], env=env, cwd=repo, timeout=15, text=True,
                                  capture_output=True, check=True, stdin=subprocess.DEVNULL).stdout

        result = {"status": "unverified"}
        try:
            result["version"] = call("--version").strip().splitlines()[0][:64]
            if name == "claude":
                meta = repo/".claude-plugin"
                meta.mkdir()
                (meta/"plugin.json").write_text(json.dumps({"name": "forkwing-probe","version": "1.0.0"}))
                data = json.loads(call("plugin","validate","--json","."))
                if data["success"] and "forkwing-probe:forkwing" in data["provides"]["skills"]:
                    result["status"] = "plugin skill recognized"
            else:
                skills = json.loads(call("debug","skill"))
                if any(s["name"] == "forkwing" and Path(s["location"]).resolve() ==
                       dest.resolve()/"SKILL.md" for s in skills):
                    result["status"] = "project skill discovered"
        except subprocess.CalledProcessError as error:
            result["exit_code"] = error.returncode
        except (OSError, ValueError, KeyError, TypeError, IndexError, subprocess.TimeoutExpired) as error:
            result["error"] = type(error).__name__
        return result


if __name__ == "__main__":
    report = dict(schema_version=1, turns=0, hosts={name: probe(name) for name in ("claude","opencode")})
    (ROOT/"out").mkdir(exist_ok=True)
    (ROOT/"out/hosts.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report))
