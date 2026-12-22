"""Public development replay. Fetch two source files and tree metadata, never execute upstream."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/forkwing/scripts"))
from core.javascript import imports

CASES = [
    ("date-fns/date-fns", "313b902b9a72c64501074db9bc2b9897d2db5140", "src/addDays/index.ts",
     {"src/constructFrom/index.ts", "src/toDate/index.ts", "src/types.ts"}),
    ("colinhacks/zod", "ca42965df46b2f7e2747db29c40a26bcb32a51d5", "src/external.ts",
     {"src/errors.ts", "src/helpers/parseUtil.ts", "src/helpers/typeAliases.ts",
      "src/helpers/util.ts", "src/types.ts", "src/ZodError.ts"}),
]


def get(url):
    return subprocess.check_output(["curl", "-q", "--max-time", "30", "-fsS", url])


def replay(repo, revision, entry, expected):
    tree = json.loads(get(f"https://api.github.com/repos/{repo}/git/trees/{revision}?recursive=1"))
    if tree["truncated"] or tree["sha"] != revision:
        raise ValueError("unverified tree")
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        for obj in tree["tree"]:
            path = Path(obj["path"])
            if (obj["mode"] != "100644" or path.parts[:1] != ("src",) or ".." in path.parts
                    or path.suffix != ".ts" or len(path.parts) > 3
                    or repo.startswith("date-fns/") and len(path.parts) == 3 and path.name != "index.ts"):
                continue
            target = root / path
            target.parent.mkdir(exist_ok=True, parents=True)
            target.touch()
        if not (root / entry).exists() or not all((root / p).exists() for p in expected):
            raise ValueError("incomplete replay inventory")
        (root / entry).write_bytes(get(f"https://raw.githubusercontent.com/{repo}/{revision}/{entry}"))
        result = imports(dict(root=root, path=entry))
        found = set(result["paths"])
        return dict(repo=repo, revision=revision, inventory=len(list(root.rglob("*.ts"))),
                    hits=len(found & expected), missed=sorted(expected - found),
                    extra=sorted(found - expected), truncated=result["truncated"])


if __name__ == "__main__":
    reports = [replay(*case) for case in CASES]
    print(json.dumps(reports, indent=2))
    sys.exit(int(any(r["missed"] or r["extra"] or r["truncated"] for r in reports)))
