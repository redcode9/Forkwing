"""Compile a lead's issue summary into a local check or an editable v1 plan."""
import re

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
    checks = required_checks(requirements)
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


def required_checks(requirements):
    require(isinstance(requirements, dict) and labels(list(requirements)), "missing requirements")
    checks = []
    for group in requirements.values():
        require(labels(group), "unchecked requirement")
        checks.extend(group)
    return list(dict.fromkeys(checks))


def assess(request):
    """Compare independently collected outcomes. Never execute submitted commands."""
    require(type(request["schema_version"]) is int and request["schema_version"] == 1,
            "unsupported evidence version")
    pins = request["pins"]
    require(pins["base"] != pins["candidate"] and re.fullmatch("[a-f0-9]{64}", pins["suite"]),
            "invalid comparison pins")
    for side in ("base", "candidate"):
        report = request[side]
        require(re.fullmatch("[a-f0-9]{40}(?:[a-f0-9]{24})?", pins[side])
                and report["revision"] == pins[side] and report["suite"] == pins["suite"],
                "unexpected revision or evaluator")
    required = set(required_checks(request["requirements"]))
    regressions = set(labels(request["regressions"]))
    controls = set(labels(request["controls"]))
    require(regressions and regressions <= required and not controls & required, "ambiguous checks")
    changed = set(labels(request["changed"]))
    implementation = set(labels(request["implementation"]))
    protected = set(labels(request["protected"]))
    def covered(path, roots):
        return any(path == root or path.startswith(root + "/") for root in roots)

    require(protected and implementation and not any(covered(p, protected) for p in implementation)
            and not any(covered(p, implementation) for p in protected), "invalid file sets")
    for path in changed | implementation | protected:
        safe(path)
    base, candidate = request["base"]["checks"], request["candidate"]["checks"]
    expected = required | controls
    require(isinstance(base, dict) and isinstance(candidate, dict)
            and (base.keys() | candidate.keys()) <= expected, "unplanned evidence")
    unknown, fixed, preexisting, failed = [], [], [], []
    for check in sorted(expected):
        before, after = base.get(check), candidate.get(check)
        if before not in ("pass", "fail") or after not in ("pass", "fail"):
            unknown.append(check)
        elif before == "fail" and after == "pass":
            fixed.append(check)
        elif before == after == "fail" and check in controls:
            preexisting.append(check)
        elif after != "pass":
            failed.append(check)
    unproven = sorted(regressions.difference(fixed))
    altered = sorted(p for p in changed if covered(p, protected))
    code_changed = any(covered(p, implementation) for p in changed)
    return dict(schema_version=1, fixed=fixed, preexisting=preexisting, failed=failed,
                unknown=unknown, unproven=unproven, altered_tests=altered, code_changed=code_changed,
                passed=code_changed and not (altered or unknown or failed or unproven))
