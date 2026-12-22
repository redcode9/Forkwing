"""Compile a lead's issue summary into a local check or an editable v1 plan."""
from .contracts import require
from .engine import graph, safe


def labels(values):
    require(isinstance(values, list) and all(isinstance(v, str) and v.strip() for v in values)
            and len(set(values)) == len(values), "expected distinct nonempty strings")
    return values


def intake(request):
    issue = request["issue"]
    require(type(issue["schema_version"]) is int and issue["schema_version"] == 1,
            "unsupported issue version")
    title, risk = issue["issue"], issue["risk"]
    require(isinstance(title, str) and title.strip() and risk in ("low", "medium", "high"),
            "invalid issue or risk")
    scope = labels(issue["scope"])
    require(scope and "." not in scope, "specify files")
    for path in scope:
        safe(path)
    requirements = issue["requirements"]
    require(isinstance(requirements, dict) and labels(list(requirements)), "missing requirements")
    checks = []
    for group in requirements.values():
        require(labels(group), "unchecked requirement")
        checks.extend(group)
    checks = list(dict.fromkeys(checks))
    summary = dict(schema_version=1, issue=title, scope=scope, requirements=requirements,
                   assumptions=labels(issue["assumptions"]), risk=risk)
    missing = sorted(set(labels(issue["permissions"])) - set(labels(request["granted"])))
    if missing:
        return dict(summary, action="blocked", missing=missing)
    if risk == "low" and len(scope) == 1:
        return dict(summary, action="local", checks=checks)

    change = dict(id="change", role="lead", needs=[], reads=scope, writes=scope,
                  resources=[], risk=risk, output=title, checks=checks)
    verify = dict(change, id="verify", needs=["change"], role="reviewer", writes=[],
                  output="Review each requirement against the integrated change")
    plan = dict(schema_version=1, nodes=[change, verify])
    graph(plan)
    return dict(summary, action="review-plan", plan=plan)
