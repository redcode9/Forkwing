from .models import route
from .contracts import require

CAPS = dict(max_active_children=3, max_total_children=6, max_depth=1, max_retries_per_task=1)


def limits(runtime):
    sources = [runtime["limits"]] + [runtime.get(k,{}) for k in ("user_limits","host_limits","resources","available")]
    for source in sources:
        require(isinstance(source,dict) and all(type(v) is int and v>=0 for v in source.values()),"invalid limits")
    return {k:min([v]+[s.get(k,v) for s in sources]) for k,v in CAPS.items()}


def allowed(runtime):
    return (runtime["capabilities"].get("spawn") is True
            and runtime.get("permission") is True and runtime.get("instructions_allow") is True
            and runtime.get("local_only",False) is False and runtime.get("depth",0) == 0
            and runtime["scope"]["agent"] == "root")


def strategy(runtime, count, role, review=False):
    if allowed(runtime) and (count >= 2 or review) and role != "lead":
        return "spawn", route(runtime, role)
    return "local", None
