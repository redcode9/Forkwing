"""Recompute paired metrics from frozen JSONL records."""
import argparse
import csv
import json
import math
import random
from collections import defaultdict
from pathlib import Path
from statistics import median, mean

if __package__:
    from .runner import digest
else:
    from runner import digest


def quantile(values,p):
    return sorted(values)[max(0,math.ceil(p*len(values))-1)]


def metrics(rows):
    wins = sum(r["success"] for r in rows)
    times = [r["seconds"] for r in rows]
    result = dict(n=len(rows),wins=wins,success=wins/len(rows),
                  median=median(times),p95=quantile(times,.95))
    for k in ("tokens","input","cache","output","cost","estimated_cost"):
        values = [r[k] for r in rows if r.get(k) is not None and
                  (k in ("cost","estimated_cost") or r.get("usage_complete",False))]
        result[k+"_coverage"] = len(values)
        result[k+"_per_success"] = sum(values)/wins if wins and len(values)==len(rows) else None
    for k in ("starts","peak","retries","conflicts","duplicates","wait","interventions","regressions","scope"):
        values = [r[k] for r in rows if r.get(k) is not None]
        result[k] = dict(n=len(values),average=mean(values) if values else None)
    return result


def paired(rows,seed,iterations=10000):
    groups = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    for r in rows:
        groups[r["category"]][r["task"]][r["arm"]].append(r)
    strata = []
    for tasks in groups.values():
        values = []
        for arms in tasks.values():
            pair = []
            for arm in ("B","C"):
                m = metrics(arms[arm])
                pair += [m["success"],sum(r["tokens"] for r in arms[arm])/m["n"]
                         if m["tokens_coverage"]==m["n"] else None]
            values.append(pair)
        strata.append(values)
    rng = random.Random(seed)
    diffs,ratios = [],[]
    complete = all(None not in p for group in strata for p in group)
    for i in range(iterations+1):
        b = c = tb = tc = 0
        for group in strata:
            weight = 1/(len(strata)*len(group))
            for p in (rng.choices(group,k=len(group)) if i else group):
                b += weight*p[0]
                c += weight*p[2]
                if complete:
                    tb += weight*p[1]
                    tc += weight*p[3]
        diffs.append(c-b)
        if b and c and tb:
            ratios.append(tc*b/(tb*c))
    def interval(samples):
        if len(samples)!=iterations+1:
            return None
        return dict(point=samples[0],ci95=[quantile(samples[1:],p) for p in (.025,.975)])
    return dict(seed=seed,iterations=iterations,success_difference=interval(diffs),
                token_ratio=interval(ratios))


def aggregate(rows,m):
    order = [[r["task"],r["rep"],r["arm"]] for r in rows]
    if order!=m["order"] or any(r["manifest"]!=digest(m) or r["schema_version"]!=1 or
            type(r["success"]) is not bool or r["synthetic"]!=m["synthetic"] for r in rows):
        raise ValueError("invalid or unmatched records")
    blocks = defaultdict(dict)
    for r in rows:
        blocks[r["task"],r["rep"]][r["arm"]] = r
    if any(set(b)!={"A","B","C"} for b in blocks.values()):
        raise ValueError("incomplete block")
    valid = [b for b in blocks.values() if not any(r.get("external_failure") for r in b.values())]
    data = [r for b in valid for r in b.values()]
    if not data:
        raise ValueError("no valid blocks")
    both = [b for b in valid if b["C"]["success"] and b["B"]["success"]]
    result = dict(schema_version=1,synthetic=m["synthetic"],scenario=m["scenario"],
        invalid_blocks=len(blocks)-len(valid),matched_successes=len(both),
        paired_median={a:median(b[a]["seconds"] for b in both) if both else None for a in "BC"},
        by_class={k:{a:metrics([r for r in data if r["category"]==k and r["arm"]==a])
                     for a in "ABC"} for k in sorted({r["category"] for r in data})},
        arms={a:metrics([r for r in data if r["arm"]==a]) for a in "ABC"},
        paired=paired(data,m["seed"],m["bootstrap"]))
    p = result["paired"]
    meets = (not m["synthetic"] and m["scenario"]=="fixed-end-to-end" and
             not any(r.get("critical",True) for r in data) and p["token_ratio"] and
             p["success_difference"]["ci95"][0]>m["thresholds"]["success"] and
             p["token_ratio"]["ci95"][1]<m["thresholds"]["tokens"])
    result["verdict"] = "synthetic only" if m["synthetic"] else ("meets margins" if meets else "inconclusive")
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input",required=True,type=Path)
    parser.add_argument("--output",required=True,type=Path)
    args = parser.parse_args()
    m = json.loads((args.input/"manifest.json").read_text())
    rows = [json.loads(line) for line in (args.input/"runs.jsonl").read_text().splitlines()]
    result = aggregate(rows,m)
    out = args.output
    out.mkdir(exist_ok=True,parents=True)
    (out/"aggregate.json").write_text(json.dumps(result,indent=2,allow_nan=False))
    with (out/"runs.csv").open("w",newline="") as file:
        writer = csv.DictWriter(file,fieldnames=sorted(set().union(*(r.keys() for r in rows))))
        writer.writeheader()
        writer.writerows(rows)
    lines = ["# Forkwing report · schema 1", "",result["verdict"],"",
             "Synthetic replay measures fixture handling only. No model ranking or savings claim."
             if m["synthetic"] else m["scenario"],"",
             "| Class | Arm | Passed | Median seconds | p95 seconds | Token coverage |",
             "|---|---|---|---|---|---|"]
    for category,arms in result["by_class"].items():
        for arm,v in arms.items():
            lines.append(f"| {category} | {arm} | {v['wins']}/{v['n']} | {v['median']:.6f} | {v['p95']:.6f} | {v['tokens_coverage']}/{v['n']} |")
    lines += ["","Paired bootstrap (C versus B)","","    "+json.dumps(result["paired"])]
    (out/"report.md").write_text("\n".join(lines)+"\n")


if __name__=="__main__":
    main()
