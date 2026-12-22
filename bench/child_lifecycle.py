"""Correlate native Codex events with the controlled provider and the OS."""
import json
import shlex
import subprocess
import sys
import time

PROFILES = {"gpt-6-luna": "low", "gpt-6.1-terra": "medium"}


def function(name, number, **arguments):
    item = dict(type="function_call", id=f"fc_{number}", call_id=f"call_{number}",
                name=name, arguments=json.dumps(arguments))
    if name != "exec_command":
        item["namespace"] = "multi_agent_v1"
    return item


def tree(marker):
    # Inspect only the two tagged fixtures. Never signal a PID reported by a tool.
    rows = subprocess.check_output(["ps", "-axww", "-o", "pid=,ppid=,command="], text=True)
    return {int(pid): int(parent) for line in rows.splitlines() if line.endswith(marker)
            for pid, parent, _ in [line.split(None, 2)]}


def sleeper(marker):
    code = ("import subprocess,sys; "
            "subprocess.run([sys.executable,'-ISB','-c','import time; time.sleep(15)',sys.argv[1]])")
    return shlex.join([sys.executable, "-ISB", "-c", code, marker])


def verify_threads(events, root, child):
    if not root or not child or child == root:
        raise ValueError("invalid thread identity")
    starts = [e["thread_id"] for e in events if e["type"] == "thread.started"]
    calls = [e["item"] for e in events if e["type"] == "item.completed"
             and e["item"]["type"] == "collab_tool_call"]
    if (starts != [root] or [item["tool"] for item in calls] != ["spawn_agent", "close_agent"]
            or any(item["status"] != "completed" or item["sender_thread_id"] != root
                   or item["receiver_thread_ids"] != [child] for item in calls)):
        raise ValueError("unverified native lifecycle")


class Lifecycle:
    def __init__(self, marker, model):
        self.model = model
        self.effort = PROFILES[model]
        self.events = []
        self.marker = marker
        self.root = self.child = None
        self.started = time.monotonic()
        self.closed = False
        self.observed = {}

    def record(self, kind, call, **fields):
        self.events.append(dict(seq=len(self.events)+1, kind=kind, call=call,
                                ms=int((time.monotonic()-self.started)*1000), **fields))

    def respond(self, request, thread, root_model):
        if request["model"] == self.model:
            if (self.child or not thread or thread == self.root
                    or request.get("reasoning", {}).get("effort") != self.effort):
                raise ValueError("unexpected child request")
            self.child = thread
            self.record("start", "worker", parent="lead", task="fixture", attempt=1,
                        model=self.model, effort=self.effort, scope=[], checks=[])
            return function("exec_command", 2, login=False, cmd=sleeper(self.marker),
                            yield_time_ms=20000)
        if request["model"] != root_model or not thread:
            raise ValueError("unexpected parent request")
        if not self.root:
            self.root = thread
            self.record("start", "lead", parent=None, task="probe", attempt=1,
                        model=root_model, effort=None, scope=[], checks=["stop"])
            return function("spawn_agent", 1, fork_context=False, message="Local fixture only",
                            model=self.model, reasoning_effort=self.effort)
        if thread != self.root:
            raise ValueError("parent thread changed")
        outputs = {e["call_id"]: json.loads(e["output"]) for e in request["input"]
                   if e.get("type") == "function_call_output"}
        if "call_3" in outputs:
            if outputs["call_3"].get("previous_status") != "running" or not self.observed:
                raise ValueError("child was not running at close")
            for _ in range(40):
                if not tree(self.marker):
                    self.closed = True
                    self.record("cancelled", "worker")
                    self.record("check", "lead", check="stop", outcome="pass")
                    return None
                time.sleep(.05)
            raise ValueError("descendant survived close")
        # The parent can ask for its next turn before the child contacts us.
        for _ in range(60):
            found = tree(self.marker)
            if len(found) == 2 and len(set(found.values()) & found.keys()) == 1:
                time.sleep(.2)
                if tree(self.marker) == found:
                    self.observed = found
                    break
            time.sleep(.05)
        if not self.observed or not self.child or outputs["call_1"]["agent_id"] != self.child:
            raise ValueError("missing child lineage")
        return function("close_agent", 3, target=self.child)

    def verify(self, events):
        verify_threads(events, self.root, self.child)
        if not self.closed or time.monotonic() - self.started >= 10 or tree(self.marker):
            raise ValueError("cancellation deadline missed")
        self.record("finish", "lead")
        return dict(schema_version=1, run="loopback", event_count=5, events=self.events)
