"""Normalize declared fixtures or host-provided facts. No native tool calls."""
from .models import resolve
from .coordinator import usage


def generic(runtime):
    return resolve(dict(runtime,host="generic"))


def codex(runtime, events, children=()):
    turns = []
    missing = False
    for index,event in enumerate(events):
        if event.get("type") in ("error", "turn.failed"):
            missing = True
        if event.get("type") == "turn.completed":
            if not event.get("usage"):
                missing = True
                continue
            u = event["usage"]
            turns.append(("root",index,"delta",[u["input_tokens"],u["cached_input_tokens"],u["output_tokens"]]))
    counts = usage(turns, ["root", *children])
    counts["partial"] |= missing
    return dict(resolve(dict(runtime,host="codex-cli")), usage=counts)


def adapt(request):
    """Normalize one authenticated host scope, with no inheritance across requests."""
    from .contracts import require
    runtime = request["runtime"]
    host = runtime["host"]
    require(host in ("codex-cli", "generic", "claude-code", "opencode"), "unsupported host")
    events = request.get("events", [])
    require(isinstance(events, list), "events must be a list")
    if host == "codex-cli":
        children = request.get("children", [])
        require(isinstance(children, list), "invalid children")
        return codex(runtime, events, children)
    require(not events, "native event parsing unavailable")
    config = request.get("configuration", {})
    if host == "generic":
        return generic(runtime)
    # Caller supplies effective role/session configuration, never a live identity.
    role = config.get("role_model")
    inherited = role is None or (host == "claude-code" and role == "inherit")
    preferred = config.get("session_model", runtime["model"]["configured"]) if inherited else role
    return resolve(dict(runtime, model=dict(runtime["model"], configured=preferred)))


def codex_events(events):
    """Stream one exec JSONL session. Store counters only, never item contents."""
    from .contracts import require
    totals = [0, 0, 0]
    completed = failed = 0
    missing = False
    for event in events:
        kind = event["type"]
        if kind in ("turn.failed", "error"):
            failed += 1
        if kind != "turn.completed":
            continue
        completed += 1
        counters = event.get("usage")
        if not counters:
            missing = True
            continue
        fields = ("input_tokens", "cached_input_tokens", "output_tokens")
        values = [counters[key] for key in fields]
        require(all(type(x) is int and x >= 0 for x in values) and values[1] <= values[0],
                "invalid token counts")
        totals = [x + y for x, y in zip(totals, values)]
    require(completed or failed, "no terminal Codex event")
    return dict(schema_version=1, completed=completed, error_events=failed,
                reported=dict(input=totals[0], cache=totals[1], output=totals[2],
                              total=totals[0] + totals[2]) if completed and not missing else None,
                child_coverage="unknown", partial=True)
