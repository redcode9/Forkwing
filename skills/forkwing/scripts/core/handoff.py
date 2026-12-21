"""Build a single bounded assignment from a fresh scheduling decision."""
import json
from .contracts import require
from .engine import decide


def encode(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()


def constraints(source):
    items = source.get("constraints", [])
    require(isinstance(items, list) and all(isinstance(s, str) and s.strip() for s in items),
            "invalid constraints")
    return items


STYLES = ("minimal", "concise", "guided", "structured")


def select_guidance(job, node, runtime, requested):
    style = job.get("guidance", "auto")
    require(style in (*STYLES, "auto"), "invalid guidance")
    if style != "auto":
        return style
    complex_task = node.get("complexity") == "high" or len(node["needs"]) > 1
    if job.get("tool_reliable") is False or job.get("previous_failure") is True:
        return "structured"
    if job["attempt"] > 1 or node["risk"] == "high" or job.get("needs_guidance") is True or complex_task:
        return "guided"
    # Never assume that the parent model is the worker. Use a scoped recommendation
    # only for an explicitly selected candidate with comparable held-out results.
    evidence = job.get("calibration", {})
    if (requested and not runtime.get("generic") and evidence.get("held_out") is True
            and evidence.get("model") == requested and evidence.get("provider") == runtime.get("provider")
            and evidence.get("host") == runtime["host"] and evidence.get("role") == node["role"]
            and node.get("task_class") and evidence.get("task_class") == node["task_class"]
            and evidence.get("style") in STYLES):
        return evidence["style"]
    return "minimal" if node["risk"] == "low" and not node["writes"] else "concise"


def handoff(state):
    job = state["assignment"]
    require(type(job["schema_version"]) is int and job["schema_version"] == 1,
            "unsupported assignment version")
    decision = decide(state)
    task = job["task"]
    action = next((a for a in decision["actions"] if a["task"] == task), None)
    require(action and action["action"] == "spawn", "task unavailable for delegation")
    node = next(n for n in state["plan"]["nodes"] if n["id"] == task)
    attempt = job["attempt"]
    require(type(attempt) is int and 1 <= attempt <= 1 + decision["limits"]["max_retries_per_task"],
            "invalid attempt")
    for field in ("goal", "base"):
        require(isinstance(job[field], str) and job[field].strip(), "missing " + field)
    require("constraints" in job, "declare constraints explicitly")
    rules = [s for source in (state, state["plan"], node, job) for s in constraints(source)]
    guidance = select_guidance(job, node, state["runtime"], action.get("requested"))

    budget = {}
    for unit, item in state.get("budget", {}).items():
        require(unit in ("cost", "seconds", "tokens"), "unknown budget unit")
        budget[unit] = {k: item[k] for k in ("remaining", "total", "hard", "next") if k in item}
    packet = dict(schema_version=1, task=task, attempt=attempt, base=job["base"],
                  goal=job["goal"], constraints=list(dict.fromkeys(rules)),
                  delegate=False, shared_budget=budget, guidance=guidance)
    for key in ("role", "risk", "output", "reads", "writes", "resources", "checks"):
        packet[key] = node[key]
    packet["return"] = "schemas/result.schema.json"
    if job.get("schema_available") is not True:
        packet["result_keys"] = "schema_version task attempt base status summary changed artifact checks risks usage"
        packet["check_keys"] = "command exit_code evidence"
    if guidance != "minimal":
        packet["stop_on"] = ["scope change", "missing permission", "revision conflict"]
    if guidance in ("guided", "structured"):
        packet["steps"] = [
            "Confirm base and allowed paths. Request missing context before acting.",
            "Stay within scope. Preserve unrelated edits. Stop on conflict.",
            "Check each criterion. Report evidence, changed paths and unresolved risks."
        ]
    if guidance == "structured":
        packet["checklist"] = {key: "report evidence or limitation" for key in node["checks"]}
        packet["on_failure"] = "Stop and report the failed step, exit code and artifact reference."
    cap = job.get("max_bytes", 4096)
    require(type(cap) is int and cap > 0, "invalid max_bytes")
    require(len(encode(packet)) + 1 <= cap, "assignment exceeds byte limit")
    return packet
