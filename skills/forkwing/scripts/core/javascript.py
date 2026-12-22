"""Conservative source suggestions for literal JavaScript and TypeScript imports."""
import posixpath
import re

from .repository import MAX_FILES, context_batch, scan

EXTENSIONS = (".ts", ".tsx", ".js", ".jsx", ".mts", ".cts", ".mjs", ".cjs")
TOKEN = re.compile(
    r"""(?P<skip>\s+|//[^\n]*|/\*(?s:.*?)(?:\*/|\Z))"""
    r"""|(?P<string>'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*"|`(?:\\.|[^`\\])*`)"""
    r"""|[\w$]+|."""
)


def specifiers(source):
    tokens = [m[0] for m in TOKEN.finditer(source) if not m["skip"]]
    tokens.extend([""] * 4)
    for i, token in enumerate(tokens):
        if token not in ("import", "require", "from") or tokens[i-1] == ".":
            continue
        value = tokens[i+1]
        if value == "(" and token != "from":
            value = tokens[i+2]
            if tokens[i+3] != ")" or not value.startswith(("'", '"')):
                yield None
                continue
        elif token == "require":
            continue
        if value.startswith(("'", '"')) and len(value) > 2 and "\\" not in value:
            yield value[1:-1]


def candidates(base):
    stem, ext = posixpath.splitext(base)
    if ext in (".js", ".jsx"):
        yield stem + ".ts"
        yield stem + ".tsx"
    elif ext in (".mjs", ".cjs"):
        yield stem + ext.replace("js", "ts")
    if ext in EXTENSIONS:
        yield base
    else:
        for path in (base, base + "/index"):
            for suffix in EXTENSIONS:
                yield path + suffix


def imports(args):
    name = args["path"]
    if not isinstance(name, str) or not name.endswith(EXTENSIONS):
        raise ValueError("expected JS or TS source")
    root = args.get("root", ".")
    source = context_batch(dict(root=root, paths=[name]))["files"][0]["content"]
    inventory = scan(dict(root=root, limit=args.get("limit", MAX_FILES)))
    available = {p for p in inventory["files"] if p.endswith(EXTENSIONS)
                 and ".generated." not in p and not {"dist", "build", "generated"} & set(p.split("/"))}
    contracts = args.get("contracts", {})
    found = set()
    dynamic = False
    for spec in specifiers(source):
        if spec is None:
            dynamic = True
        elif spec.startswith(("./", "../")):
            base = posixpath.normpath(posixpath.join(posixpath.dirname(name), spec))
            match = next((p for p in candidates(base) if p in available), None)
            if match:
                found.add(match)
        elif contracts.get(spec) in available:
            found.add(contracts[spec])
    return dict(paths=sorted(found - {name}), dynamic=dynamic, truncated=inventory["truncated"])
