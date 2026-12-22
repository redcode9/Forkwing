"""Plan a five-arm comparison. No live execution is implemented."""
import argparse
import json
import math
import random
from pathlib import Path

if __package__:
    from .revisions import valid_revision
    from .competitive import assess
    from .efficiency import check, blockers
else:
    from revisions import valid_revision
    from competitive import assess
    from efficiency import check, blockers

DEFAULT = Path(__file__).parent / "manifests" / "compare.json"
EXPECTED = {"A": [], "B": ["superpowers"], "C": ["oh-my-openagent"],
            "D": ["forkwing-generic"], "E": ["forkwing-adaptive"]}


def matrix(manifest):
    arms = manifest["arms"]
    tasks = manifest["tasks"]
    repetitions = manifest["repetitions"]
    if (manifest["schema_version"] != 1 or list(arms) != list(EXPECTED)
            or not tasks or len(tasks) != len(set(tasks))
            or any(not isinstance(t, str) or not t.isidentifier() for t in tasks)
            or type(repetitions) is not int or repetitions < 1
            or any(arms[a]["skills"] != EXPECTED[a] for a in EXPECTED)):
        raise ValueError("invalid matrix or skill inventory")
    rng = random.Random(manifest["seed"])
    return [[task, rep, arm] for task in tasks for rep in range(repetitions)
            for arm in rng.sample(list(EXPECTED), len(EXPECTED))]


def preflight(manifest, loaded, observed_revisions):
    matrix(manifest)
    if loaded != EXPECTED:
        raise ValueError("loaded skill inventory mismatch")
    pins = {a: manifest["arms"][a].get("revision") for a in EXPECTED}
    if (not all(map(valid_revision, pins.values()))
            or observed_revisions != pins):
        raise ValueError("missing, invalid or mismatched revision pins")
    limits = manifest["limits"]
    if any(type(limits.get(k)) not in (int, float) or not math.isfinite(limits[k]) or limits[k] <= 0
           for k in ("seconds", "tokens", "cost")):
        raise ValueError("missing or invalid budget")
    if not manifest.get("host") or not manifest.get("model"):
        raise ValueError("missing host or model")


def compare(manifest, records):
    """Validate complete external records and describe paired blocks by host."""
    planned = {tuple(row) for row in matrix(manifest)}
    seen = {}
    for record in records:
        if not isinstance(record, dict):
            raise ValueError("record must be an object")
        task, rep, arm = (record.get(k) for k in ("task", "rep", "arm"))
        if not isinstance(task, str) or type(rep) is not int or not isinstance(arm, str):
            raise ValueError("invalid record key")
        key = (task, rep, arm)
        if key not in planned or key in seen:
            raise ValueError("unexpected or duplicate record")
        if (not isinstance(record.get("host"), str) or not record["host"].strip()
                or type(record.get("success")) is not bool):
            raise ValueError("invalid host or success")
        for field in ("tokens", "cost"):
            value = record.get(field)
            if value is not None and (type(value) not in (int, float)
                                      or not math.isfinite(value) or value < 0):
                raise ValueError("invalid " + field)
        seen[key] = record
    if set(seen) != planned:
        raise ValueError("incomplete matched matrix")
    same_host, cross_host = [], []
    for task in manifest["tasks"]:
        for rep in range(manifest["repetitions"]):
            block = {arm: seen[(task, rep, arm)] for arm in EXPECTED}
            hosts = {r["host"] for r in block.values()}
            result = {"task": task, "rep": rep,
                      "arms": {a: {k: block[a].get(k) for k in
                              ("host", "success", "tokens", "cost")} for a in EXPECTED}}
            (same_host if len(hosts) == 1 else cross_host).append(result)
    return {"same_host": same_host, "cross_host": cross_host,
            "usage_coverage": {field: sum(r.get(field) is not None for r in seen.values())
                               for field in ("tokens", "cost")},
            "records": len(seen)}


def efficiency(manifest, records):
    compare(manifest, records)
    return check(manifest, records)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=DEFAULT)
    parser.add_argument("--paired", action="store_true", help="include task-clustered offline statistics")
    parser.add_argument("--efficiency", action="store_true", help="check five-arm confirmation margins")
    parser.add_argument("--competitive", action="store_true", help="joint repository-level bounds")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--dry-run", action="store_true")
    group.add_argument("--live", action="store_true")
    group.add_argument("--results", type=Path, help="external JSONL records")
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text())
    rows = matrix(manifest)
    if (args.efficiency or args.competitive) and not args.results:
        parser.error("confirmation checks require --results")
    if args.live:
        parser.error("live execution disabled: no isolated driver or budget enforcement")
    if args.results:
        try:
            records = [json.loads(line) for line in args.results.read_text().splitlines() if line.strip()]
            result = compare(manifest, records)
            if args.paired:
                try:
                    from .paired import analyze
                except ImportError:
                    from paired import analyze
                result["paired"] = analyze(manifest, records, seed=manifest["seed"])
            if args.competitive:
                result["competitive"] = assess(manifest, records)
            if args.efficiency:
                result["efficiency"] = check(manifest, records)
            print(json.dumps(result, sort_keys=True, allow_nan=False))
        except (ValueError, KeyError) as exc:
            parser.error(str(exc))
        return
    print(json.dumps({"matrix": rows, "runs": len(rows), "arms": manifest["arms"],
                      "limits": manifest["limits"], "cost": "unknown",
                      "usage_coverage": "unknown", "host_comparison": "unclassified",
                      "confirmation_blockers": blockers(manifest), "ready": False}, sort_keys=True))


if __name__ == "__main__":
    main()
