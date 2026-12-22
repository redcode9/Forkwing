"""One normalized request per process. Local catalog reads require explicit opt-in."""
import json
import sys

from core.handoff import handoff, encode
from core.engine import decide
from core.models import resolve
from core.contracts import require, validate


def adapt(request):
    from core.adapters import adapt as normalize
    return normalize(request)


def check_result(request):
    result = validate("result", request)
    return dict(schema_version=1, task=result["task"], status=result["status"],
                shape_valid=True, verified=False)


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate JSON field")
    return result


def invalid_number(_):
    raise ValueError("nonfinite JSON number")


def main():
    commands = {"resolve": resolve, "decide": decide, "handoff": handoff, "adapt": adapt, "check-result": check_result}
    try:
        if sys.argv[1:2] == ["failures"]:
            from core.failures import failures_cli
            return failures_cli(sys.argv[2:])
        _, command = sys.argv
        if command == "codex-events":
            from core.adapters import codex_events
            events = (json.loads(line, object_pairs_hook=unique, parse_constant=invalid_number)
                      for line in sys.stdin if line.strip())
            report = codex_events(events)
            sys.stdout.buffer.write(encode(report) + b"\n")
            return int(bool(report["error_events"]))
        request = json.load(sys.stdin, object_pairs_hook=unique, parse_constant=invalid_number)
        if command == "review":
            from core.review import packet
            require(request.get("root", ".") == ".", "run at requested root")
            response = packet(request)
        elif command == "assess":
            from core.issue import assess
            response = assess(request)
        elif command == "intake":
            from core.issue import intake
            response = intake(request)
        elif command == "explain":
            from core.ledger import replay
            response = replay(request)
        elif command == "recommend-local":
            import time
            from core.recommend import recommend
            response = recommend(request, now=time.time())
        elif command == "local-models":
            from core.local import discover
            response = discover(request)
        elif command == "resolve" and request.get("discover_local") is True:
            from core.local import adapt_local
            response = adapt_local(resolve(request))
        elif command.startswith("repository."):
            from core.repository import COMMANDS
            require(request.get("root", ".") == ".", "run at requested root")
            if command == "repository.js_imports":
                from core.javascript import imports
                handler = imports
            else:
                handler = COMMANDS[command]
            response = dict(schema_version=1, **handler(request))
        else:
            response = commands[command](request)
        sys.stdout.buffer.write(encode(response) + b"\n")
        if command in ("assess", "review") and not response["passed"]:
            return 1
        if command == "decide" and response["actions"][0]["reason"] == "failed":
            return 1
    except (ValueError, KeyError, TypeError, AttributeError, OSError, OverflowError, RecursionError) as error:
        message = "invalid run ledger" if sys.argv[1:2] == ["explain"] else str(error)
        print(json.dumps({"error": message}), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
