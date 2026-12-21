import json
import re
from .contracts import ROOT, require, validate


def family(provider, name, registry=None):
    if not provider or not name:
        return "generic"
    profiles = json.loads((ROOT/"profiles/families.json").read_text())
    if registry is None:
        registry = json.loads((ROOT/"profiles/aliases.json").read_text())
    aliases = {}
    for key, target in registry["aliases"]:
        require(key not in aliases and key not in profiles and
                key.partition(":")[0] == target.partition(":")[0], "ambiguous alias")
        aliases[key] = target
    for start in aliases:
        seen = set()
        current = start
        while current in aliases:
            require(current not in seen, "alias cycle")
            seen.add(current)
            current = aliases[current]
        require(current in profiles, "unknown alias")
        aliases[start] = current
    key = provider + ":" + name
    exact = profiles.get(aliases.get(key, key))
    if exact:
        return exact["family"]
    matches = [f for p,f in registry["patterns"] if p.partition(":")[0] == provider
               and re.fullmatch(p.partition(":")[2], name)]
    require(len(matches) <= 1, "ambiguous pattern")
    return matches[0] if matches else "generic"


def resolve(runtime):
    validate("runtime", runtime)
    model = runtime["model"]
    ids = {e["id"] for e in model["evidence"]
           if e["source"] in ("host.turn", "host.agent")
           and e.get("scope", runtime["scope"]) == runtime["scope"]}
    if model["observed"]:
        ids.add(model["observed"])
    observed = next(iter(ids)) if len(ids) == 1 else None
    profile = family(runtime.get("provider"), observed) if not runtime.get("generic") else "generic"
    return {**runtime, "model":{**model,"observed":observed,"conflict":len(ids)>1,
                               "family":profile}}


def route(runtime, role):
    mandatory = runtime.get("required_child")
    if runtime["capabilities"].get("select_child_model") is not True:
        require(not mandatory, "mandatory child selection unavailable")
        return None
    eligible = [c for c in runtime.get("catalog", []) if isinstance(c, dict)
                and c.get("provider") == runtime.get("provider") and c.get("provider")
                and all(c.get(k) is True for k in ("available","data_allowed","authorized"))
                and set(runtime.get("required_tools", [])) <= set(c.get("tools", []))]
    if mandatory:
        require(any(c["id"] == mandatory for c in eligible), "mandatory model unavailable")
        return mandatory
    if runtime.get("generic") or runtime.get("model", {}).get("conflict"):
        return None
    options = [(c["cost"], c["id"]) for c in eligible if c.get("role") == role
               and c.get("comparable") is True and "quality_floor" in runtime
               and c["quality"] >= runtime["quality_floor"]]
    return min(options)[1] if options else None
