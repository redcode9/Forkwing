"""Measure request plus response, including hashes, on the same updated files."""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/forkwing/scripts"))
from core.repository import context_batch, reusable_hashes
from core.handoff import encode


def exchange(directory, request):
    result = dict(schema_version=1, **context_batch(dict(request, root=directory)))
    size = len(encode(request)) + len(encode(result)) + 2
    return result["files"], size


def trial(directory, lines):
    paths = [f"f{i:03}.txt" for i in range(100)]
    for name in paths:
        Path(directory, name).write_text(("synthetic content " + name + "\n") * lines)
    request = {"paths": paths}
    first, initial = exchange(directory, request)
    prior = {item["path"]: item["hash"] for item in first}
    Path(directory, paths[0]).write_text("changed\n")
    full, baseline = exchange(directory, request)
    updates, incremental = exchange(directory, dict(request, hashes=prior))
    chosen = reusable_hashes(first)
    adaptive_files, adaptive = exchange(directory, dict(request, hashes=chosen) if chosen else request)
    if adaptive_files != (updates if chosen else full):
        raise ValueError("unexpected adaptive payload")
    content = {item["path"]: item["content"] for item in first}
    changed = [item for item in updates if not item["unchanged"]]
    content.update({item["path"]: item["content"] for item in changed})
    if len(changed) != 1 or content != {item["path"]: item["content"] for item in full}:
        raise ValueError("incremental reconstruction mismatch")
    return dict(lines_per_original=lines, initial=initial, adaptive=adaptive, full=baseline, incremental=incremental,
                reduction_pct=round(100*(1-incremental/baseline), 2))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        report = dict(schema_version=1, synthetic=True, files=100, changed=1,
                      unit="UTF-8 request and response bytes",
                      trials=[trial(directory, lines) for lines in (1, 20)])
    (ROOT/"out").mkdir(exist_ok=True)
    (ROOT/"out/incremental.json").write_text(json.dumps(report, indent=2)+"\n")
    print(json.dumps(report))
