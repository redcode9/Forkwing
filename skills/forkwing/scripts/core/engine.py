import math
from itertools import combinations
from pathlib import Path, PureWindowsPath
from graphlib import TopologicalSorter
from .contracts import validate, require
from .policy import allowed, limits, strategy
from .models import resolve


def safe(name, root=Path(".")):
    path = Path(name)
    require(not PureWindowsPath(name).drive and "\\" not in name and not path.is_absolute()
            and ".." not in path.parts and ".git" not in name.lower().split("/")
            and str(path) == name and not any(ord(c)<32 for c in name), "unsafe path")
    current = root
    for part in path.parts:
        current /= part
        require(not current.is_symlink(), "symlink")
    require(current.resolve().is_relative_to(root.resolve()), "outside workspace")
    return current


def _ranked(plan, root):
    nodes = validate("plan",plan)["nodes"]
    by_id = {n["id"]:n for n in nodes}
    require(len(nodes)==len(by_id), "duplicate ID")
    deps = {}
    for key,n in sorted(by_id.items()):
        require(set(n["needs"]) <= by_id.keys(), "missing dependency")
        require(not n["writes"] or n["role"] in ("lead","builder"), "read-only role")
        for path in n["reads"]+n["writes"]:
            safe(path,root)
        deps[key] = sorted(n["needs"])
    order = list(TopologicalSorter(deps).static_order())
    weighted = all("estimated_ms" in n for n in nodes)
    score = dict.fromkeys(order,0)
    for key in reversed(order):
        score[key] += by_id[key]["estimated_ms"] if weighted else 1
        for parent in deps[key]:
            score[parent] = max(score[parent],score[key])
    return {k:by_id[k] for k in sorted(order,key=lambda k:(-score[k],k))}, score


def graph(plan, root=Path(".")):
    return _ranked(plan, root)[0]


def conflict(a,b,isolated):
    if set(a["resources"]) & set(b["resources"]):
        return True
    if a["writes"] and b["writes"] and not isolated:
        return True
    for x,y in ((a,b),(b,a)):
        for p in x["writes"]:
            for q in y["reads"]+y["writes"]:
                left,right = Path(p.casefold()),Path(q.casefold())
                if left.is_relative_to(right) or right.is_relative_to(left):
                    return True
    return False


def compatible_batch(nodes, eligible, scores, slots, isolated):
    """Maximize combined remaining-path rank, then width, then plan priority."""
    if len(eligible) > 32 or not 1 <= slots <= 3:
        raise ValueError("batch search outside bounds")
    blocked = {(a, b) for a, b in combinations(eligible, 2)
               if conflict(nodes[a], nodes[b], isolated)}
    best, value = (), (0, 0)
    for width in range(1, slots + 1):
        for batch in combinations(eligible, width):
            if any(pair in blocked for pair in combinations(batch, 2)):
                continue
            candidate = (sum(scores[k] for k in batch), width)
            if candidate > value:
                best, value = batch, candidate
    return list(best)


def reserve(budget, assignments=1):
    require(isinstance(budget, dict) and budget.keys() <= {"seconds","tokens","cost"}, "invalid budget")

    for key in ("seconds","tokens","cost"):
        if key in budget:
            item = budget[key]
            require(all(type(x) in (float,int) and math.isfinite(x) and x >= 0 for x in
                        (item["total"],item["remaining"],item.get("next",0))),"budget")
            require(item["remaining"] <= item["total"], "remaining exceeds budget")
            require(type(item.get("hard", False)) is bool, "invalid hard limit")
            if item.get("hard") and item.get("enforced") is not True:
                return "hard limit unenforceable"
            if item["remaining"] - assignments * item.get("next",0) <= item["total"]*.15:
                return "verification reserve"


def decide(state, root=Path(".")):
    runtime = resolve(state["runtime"])
    nodes, scores = _ranked(state["plan"], root)
    status = dict.fromkeys(nodes,"pending")
    require(isinstance(state["states"],dict),"states must be an object")
    status.update(state["states"])
    require(status.keys()==nodes.keys() and set(status.values()) <= set(
        "pending ready running submitted verified blocked failed cancelled".split()),"invalid states")
    for key,n in nodes.items():
        if status[key] in ("running","submitted","verified"):
            require(all(status[p]=="verified" for p in n["needs"]), "unverified prerequisite")
    cap = limits(dict(runtime, available=state.get("resources",{})))
    actions = []
    def add(action, task, reason, **extra):
        actions.append(dict(action=action,task=task,reason=reason,**extra))
    def result():
        return validate("decision",dict(schema_version=1,limits=cap,actions=actions))
    active = [k for k in nodes if status[k]=="running" or k in state.get("quarantine",[])]
    require(set(state.get("quarantine", [])) <= nodes.keys(), "unknown quarantine")
    ready = [k for k,n in nodes.items() if k not in active and status[k] in ("pending","ready")
             and all(status[p]=="verified" for p in n["needs"])]
    isolated = (runtime["capabilities"].get("isolated_writes") is True
                and runtime.get("copies_verified") is True and runtime.get("boundaries_enforced") is True)
    for k,n in nodes.items():
        if status[k]=="submitted":
            earlier = list(nodes)[:list(nodes).index(k)]
            if n["writes"] and any(nodes[p]["writes"] and status[p]=="running" for p in earlier):
                continue
            add("integrate" if n["writes"] and k not in state.get("integrated",[]) else "verify",
                k,"check submitted evidence")
            return result()
    history = state.get("history")
    if history is not None:
        require(isinstance(history, dict), "invalid history")
    if history:
        for field in ("serial","parallel","startup","exchange","integration"):
            value = history[field]
            require(type(value) in (float,int) and math.isfinite(value) and value>=0, "invalid history")
    parallel = not history or history["serial"] > sum(history[x] for x in ("parallel","startup","exchange","integration"))
    selected = active + [k for k in nodes if status[k]=="submitted"]
    candidates = []
    for k in ready:
        if not any(conflict(nodes[k],nodes[p],isolated) for p in selected):
            candidates.append(k)
            selected.append(k)
    reason = reserve(state.get("budget",{}))
    starts = state.get("starts",len(active))
    require(type(starts) is int and starts>=0,"invalid starts")
    # Running tasks may include local work. Count unknown active owners conservatively.
    starts = max(starts, len(active))
    slots = min(cap["max_active_children"]-len(active),cap["max_total_children"]-starts,
                3 if history else 2-len(active)) if cap["max_depth"] else 0
    significant = sum(nodes[k].get("substantial",True) is True for k in candidates+active)
    if slots and reserve(state.get("budget",{}),2):
        slots = min(slots,1)
    if (state["plan"].get("batch_search") and parallel and slots >= 2 and not reason
            and 2 <= len(ready) <= 32 and all(nodes[k]["role"] == "builder"
            and nodes[k].get("substantial", True) is True for k in ready)
            and allowed(runtime)):
        width = min(slots, len(ready))
        while width >= 2 and reserve(state.get("budget", {}), width):
            width -= 1
        if width >= 2:
            held = active + [k for k in nodes if status[k] == "submitted"]
            eligible = [k for k in ready if not any(conflict(nodes[k], nodes[p], isolated)
                                                   for p in held)]
            candidates = compatible_batch(nodes, eligible, scores, width, isolated)
            significant = len(candidates) + sum(nodes[k].get("substantial", True) is True for k in active)
    for k in candidates:
        n = nodes[k]
        review = n["role"]=="reviewer" and n["risk"]=="high"
        if reason or reserve(state.get("budget",{}),len(actions)+1):
            break
        count = significant if parallel and n.get("substantial",True) and slots+len(active)+len(actions)>=2 else 1
        mode,model = strategy(runtime,count,n["role"],review) if slots>0 else ("local",None)
        if mode=="local":
            if not actions:
                add(mode,k,"second local check" if review else "single task, limit or overhead")
            break
        add(mode,k,"independent review" if review else "independent work",requested=model)
        slots -= 1
        if not slots:
            break
    if not actions:
        if active:
            add("wait",None,"active work or quarantine")
        elif all(s=="verified" for s in status.values()):
            add("verify" if state.get("final") is None else "stop",None,
                "final checks" if state.get("final") is None else ("complete" if state["final"] is True else "failed"))
        else:
            add("stop",None,reason or "incomplete dependencies")
    return result()
