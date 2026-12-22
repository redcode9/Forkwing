"""Private, read-only review packets for two committed Git trees."""
import ast
import hashlib
import warnings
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


def python_syntax(request, candidate, changed, keep):
    """Compile bounded, regular committed Python files without loading codecs."""
    errors = []
    cookie = re.compile(r"^[ \t\f]*#.*?coding[:=][ \t]*([-_.a-zA-Z0-9]+)")
    paths = sorted(set(changed) | set(keep))
    require(len(paths) <= 100, "split large syntax reviews")
    for path in paths:
        if not path.endswith(".py"):
            continue
        entry = _git(request, ["--no-replace-objects", "ls-tree", "-z", candidate, "--", path])
        if not entry:  # Deleted in the candidate.
            if path in keep:
                errors.append(path + ": required module missing")
            continue
        try:
            metadata, name = entry.rstrip(b"\0").split(b"\t", 1)
            mode, kind, oid = metadata.split()
            if name.decode("utf-8") != path or mode not in (b"100644", b"100755") or kind != b"blob":
                errors.append(path + ": not a regular Python file")
                continue
            data = _git(request, ["--no-replace-objects", "cat-file", "blob", oid.decode("ascii")])
            if len(data) > MAX_BYTES:
                errors.append(path + ": Python file too large")
                continue
            source = data.decode("utf-8-sig")
            lines = source.splitlines()[:2]
            for line in lines:
                match = cookie.match(line)
                if match and match.group(1).lower().replace("_", "-") not in ("utf-8", "utf8"):
                    raise ValueError("unsupported encoding")
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", SyntaxWarning)
                tree = ast.parse(source, filename=path)
                compile(tree, path, "exec", dont_inherit=True)
            definitions = {node.name for node in tree.body if isinstance(
                node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}
            for name in keep.get(path, []):
                if name not in definitions:
                    errors.append(f"{path}: missing definition {name}")
        except (UnicodeError, SyntaxError, ValueError, OverflowError, MemoryError, RecursionError) as exc:
            line = getattr(exc, "lineno", None)
            errors.append(path + (f": invalid Python at line {line}" if line else ": invalid Python or encoding"))
    return errors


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
    syntax = request.get("python_syntax", False)
    require(type(syntax) is bool, "invalid python_syntax")
    keep = request.get("python_keep", {})
    require(isinstance(keep, dict) and (syntax or "python_keep" not in request),
            "python_keep requires syntax verification")
    for path, names in keep.items():
        require(path in scope and path.endswith(".py") and labels(names)
                and all(name.isidentifier() for name in names), "invalid required definitions")
    if keep:
        result["python_keep"] = keep
    if syntax:
        result["python_syntax"] = True
        result["python_syntax_errors"] = python_syntax(request, candidate, changed, keep)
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
    if syntax and result["python_syntax_errors"]:
        reasons.append("Python syntax verification failed")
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
