"""Private, read-only review packets for two committed Git trees."""
import hashlib
import json
import re

from .contracts import require
from .issue import labels
from .repository import MAX_BYTES, _git


def patch(request, base, candidate, *options):
    data = _git(request, ["--no-replace-objects", "diff", "--no-ext-diff", "--no-textconv",
                          "--no-color", "--no-renames", "--ignore-submodules=none",
                          *options, base, candidate, "--"])
    require(len(data) <= MAX_BYTES, "diff too large, split the change")
    return data.decode("utf-8")


def packet(request):
    require(type(request["schema_version"]) is int and request["schema_version"] == 1,
            "unsupported review version")
    base, candidate = request["base"], request["candidate"]
    for pin in (base, candidate):
        require(re.fullmatch("[a-f0-9]{40}(?:[a-f0-9]{24})?", pin), "full revision required")
        actual = _git(request, ["--no-replace-objects", "rev-parse", "--verify", pin + "^{commit}"])
        require(actual.strip().decode() == pin, "unexpected revision")
    scope, required = labels(request["scope"]), labels(request["required"])
    author, rollback = request["author"], request["rollback"]
    require(scope and required and labels([author]) and labels([rollback]), "missing review fields")
    changed = patch(request, base, candidate, "--name-only", "-z").split("\0")[:-1]
    require(changed, "empty diff")
    outside = sorted(set(changed) - set(scope))
    result = dict(schema_version=1, base=base, candidate=candidate, scope=scope, author=author,
                  changed=changed, outside=outside, required=required, risks=labels(request["risks"]),
                  rollback=rollback, diff=patch(request, base, candidate, "--binary", "--full-index"))
    digest = hashlib.sha256(json.dumps(result, sort_keys=True).encode()).hexdigest()
    review = request.get("review", {})
    reviewer = review.get("reviewer")
    checks = review.get("checks", [])
    require(isinstance(checks, list), "invalid results")
    for check in checks:
        require(type(check["exit"]) is int and isinstance(check["command"], list)
                and check["command"] and all(isinstance(s, str) for s in check["command"]),
                "missing command evidence")
    ids = labels([check["id"] for check in checks])
    reasons = []
    if outside:
        reasons.append("scope")
    if not isinstance(reviewer, str) or not reviewer.strip() or reviewer.strip() == author.strip():
        reasons.append("independent reviewer required")
    if review.get("digest") != digest or review.get("verdict") != "approve":
        reasons.append("approval for this diff required")
    if set(ids) != set(required) or any(c["exit"] != 0 for c in checks):
        reasons.append("incomplete or failed checks")
    return dict(result, digest=digest, reviewer=reviewer, checks=checks,
                blockers=reasons, passed=not reasons)
