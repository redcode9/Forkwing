"""Replay a private run. Only fixed labels and numeric references leave this module."""
from .contracts import require
from .coordinator import usage

TERMINAL = ("finish", "timeout", "failed", "cancelled")


def label(value):
    return isinstance(value, str) and bool(value.strip())


def replay(ledger):
    require(type(ledger.get("schema_version")) is int and ledger["schema_version"] == 1
            and label(ledger.get("run")), "invalid ledger")
    count, events = ledger.get("event_count"), ledger.get("events")
    require(type(count) is int and count > 0 and isinstance(events, list), "invalid manifest")
    ordered, receipts, charges, ended = {}, set(), [], set()
    for event in events:
        seq, call, kind = event.get("seq"), event.get("call"), event.get("kind")
        require(type(seq) is int and 1 <= seq <= count and seq not in ordered
                and label(call) and type(event.get("ms")) is int and event["ms"] >= 0
                and kind in ("start", "check", *TERMINAL), "invalid event")
        ordered[seq] = event
        if kind in TERMINAL:
            require(call not in ended, "duplicate terminal")
            ended.add(call)
            receipt = event.get("receipt")
            if receipt is not None:
                require(label(receipt) and receipt not in receipts, "invalid or repeated receipt")
                receipts.add(receipt)
                if event.get("tokens") is not None:
                    require(isinstance(event["tokens"], list), "invalid tokens")
                    charges.append((call, seq, "delta", event["tokens"]))

    # Missing records can change ownership and retry order. Never guess either.
    if len(ordered) != count:
        return dict(schema_version=1, usage=None, timeline=None, pending=None,
                    missing=count - len(ordered))

    calls, active, attempts, pending = {}, set(), {}, {}
    timeline = []
    previous = 0
    for seq in range(1, count + 1):
        event = ordered[seq]
        call, kind, ms = event["call"], event["kind"], event["ms"]
        require(ms >= previous, "clock moved backwards")
        previous = ms
        row = dict(seq=seq, ms=ms, kind=kind)
        if kind == "start":
            task, attempt, parent = event.get("task"), event.get("attempt"), event["parent"]
            require(call not in calls and label(task) and type(attempt) is int
                    and (parent is None or parent in active), "invalid start")
            for key in ("scope", "checks"):
                values = event.get(key)
                require(isinstance(values, list) and all(map(label, values))
                        and len(set(values)) == len(values), "invalid assignment")
            for key in ("model", "effort"):
                require(event[key] is None or label(event[key]), "invalid observation")
            number, last = attempts.get(task, (0, None))
            require(attempt == number + 1 and last not in active, "invalid retry")
            attempts[task] = attempt, call
            calls[call] = len(calls) + 1
            active.add(call)
            pending[call] = set(event["checks"])
            row.update(parent=calls.get(parent), attempt=attempt,
                       decision="retry" if last else "delegate" if parent else "start",
                       observed=event["model"] is not None, effort_known=event["effort"] is not None)
        else:
            require(call in active, "event outside active attempt")
            if kind == "check":
                outcome = event.get("outcome")
                require(outcome in ("pass", "fail", "denied"), "invalid outcome")
                row["outcome"] = outcome
                if outcome == "pass":
                    pending[call].discard(event["check"])
            else:
                active.remove(call)
        timeline.append(dict(row, call=calls[call]))

    totals = usage(charges, calls)
    return dict(schema_version=1, timeline=timeline, missing=0,
                pending=[calls[c] for c in calls if pending[c]],
                usage=None if active or totals.pop("partial") else totals)
