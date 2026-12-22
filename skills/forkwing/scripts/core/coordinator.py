"""Local simulator. The lead supplies authenticated host facts and test outcomes."""
import copy
import hashlib
import json
import os
import stat
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from .contracts import validate, require
from .engine import graph, decide, safe
from .policy import limits


def digest(data):
    return hashlib.sha256(data).hexdigest()


def snapshot(root):
    return {str(p.relative_to(root)):digest(p.read_bytes())
            for p in root.rglob("*") if ".git" not in p.relative_to(root).parts
            and not p.is_symlink() and p.is_file()}


def usage(events, agents):
    totals = {}
    seen, last = {}, {}
    for agent, seq, kind, values in events:
        require(type(seq) is int and seq >= 0 and kind in ("delta", "cumulative")
                and len(values) == 3 and all(type(x) is int and x >= 0 for x in values)
                and values[1] <= values[0], "usage")
        key = (agent, seq)
        event = (kind, tuple(values))
        if key in seen:
            require(seen[key] == event, "conflicting usage replay")
            continue
        seen[key] = event
        require(seq > last.get(agent, -1), "out-of-order usage")
        last[agent] = seq
        previous = totals.get(agent, [0]*3)
        if kind == "cumulative":
            require(all(x >= y for x, y in zip(values, previous)), "usage counter decreased")
            totals[agent] = list(values)
        else:
            totals[agent] = [x+y for x, y in zip(previous, values)]
    counts = [sum(t[i] for t in totals.values()) for i in range(3)]
    return dict(input=counts[0],cache=counts[1],output=counts[2],
                total=counts[0]+counts[2],partial=set(agents)!=set(totals))


class Run:
    def __init__(self,state,root):
        self.root = Path(root).resolve()
        self.nodes = graph(state["plan"],self.root)
        self.state = state
        self.status = state["states"]
        self.attempt = dict.fromkeys(self.nodes,0)
        self.workers = {}
        self.revisions = {}
        self.hashes = {}
        self.results = {}
        self.baseline = snapshot(self.root)
        self.initial = {}
        self.log = Path(tempfile.mkdtemp(prefix="forkwing-"))/"events.jsonl"
        self.seq = 0
        self.start_time = time.monotonic()

    def move(self,k,status,reason):
        self.status[k] = status
        self.seq += 1
        event = dict(schema_version=1,run=digest(self.state["runtime"]["scope"]["run"].encode()),
                     task=digest(k.encode()),attempt=self.attempt[k],sequence=self.seq,
                     utc=datetime.now(timezone.utc).isoformat(),duration=time.monotonic()-self.start_time,
                     event=status,reason=reason,agent=self.workers.get(k),observed=None,
                     usage=None,artifact=self.hashes.get(k))
        with self.log.open("a") as out:
            print(json.dumps(validate("event",event)),file=out)

    def start(self,k,worker,base):
        actions = decide(self.state,self.root)["actions"]
        action = next((a for a in actions if a["task"]==k and a["action"] in ("spawn","local")),None)
        require(action,"not ready")
        require(base and snapshot(self.root)==self.baseline,"replan changed workspace")
        self.attempt[k] += 1
        self.revisions[k] = base
        self.initial[k] = self.baseline.copy()
        self.workers[k] = digest(worker.encode())
        self.hashes.pop(k,None)
        self.move(k,"ready","dependencies verified")
        if action["action"]=="spawn":
            self.state["starts"] = self.state.get("starts",0)+1
        self.move(k,"running",action["action"])
        return self.attempt[k]

    def submit(self,result,worker,patch):
        k = validate("result",result)["task"]
        if (self.status.get(k)!="running" or self.attempt[k]!=result["attempt"] or
            self.workers[k]!=digest(worker.encode())):
            return False
        require(result["base"]==self.revisions[k],"revision mismatch")
        if result["status"]=="needs_context":
            return False
        if result["status"]!="completed":
            self.move(k,result["status"],"worker outcome")
            return False
        require(set(result["changed"])==patch.keys() <= set(self.nodes[k]["writes"]),"scope")
        for name,value in patch.items():
            safe(name,self.root)
            require(isinstance(value,str),"text files only")
        require(not patch or result["artifact"],"missing artifact")
        self.hashes[k] = digest(json.dumps(patch,sort_keys=True).encode())
        self.results[k] = patch.copy()
        self.move(k,"submitted","await lead")
        return True

    def interrupt(self,k,reason,exited=True):
        require(self.status[k] in ("running","submitted"),"inactive")
        require(k not in self.state.get("integrated", []), "verify integrated work before retry")
        self.move(k,"cancelled",reason if reason in ("timeout","transient","denied") else "failure")
        if not exited:
            self.state.setdefault("quarantine",[]).append(k)
            if reason in ("timeout", "transient"):
                self.state.setdefault("retry_on_exit", []).append(k)
        elif reason in ("timeout","transient") and self.attempt[k]<=limits(self.state["runtime"])["max_retries_per_task"]:
            self.move(k,"pending","retry")

    def release(self, k, worker):
        """Lead confirms a quarantined worker has exited before releasing its paths."""
        held = self.state.get("quarantine", [])
        require(k in held and self.workers[k] == digest(worker.encode()), "unknown worker")
        held.remove(k)
        if self.attempt[k] <= limits(self.state["runtime"])["max_retries_per_task"] and k in self.state.get("retry_on_exit", []):
            self.state["retry_on_exit"].remove(k)
            self.move(k, "pending", "retry after exit")

    def resume(self,workers,patches):
        current = snapshot(self.root)
        changed = {p for p in current.keys() | self.baseline.keys() if current.get(p)!=self.baseline.get(p)}
        valid = True
        stale = set()
        for k in self.nodes:
            if self.status.get(k) in ("running","submitted","verified"):
                paths = self.nodes[k]["reads"] + self.nodes[k]["writes"]
                affected = any(Path(p).is_relative_to(q) or Path(q).is_relative_to(p)
                               for p in changed for q in paths)
                active = self.status[k]!="verified"
                mismatch = active and (workers.get(k)!=self.workers[k] or
                            patches.get(k)!=self.hashes.get(k))
                if affected or mismatch or stale.intersection(self.nodes[k]["needs"]):
                    stale.add(k)
                    self.move(k,"blocked","replan stale work")
                    valid = False
        self.baseline = current
        return valid

    def integrate(self,k):
        action = decide(self.state,self.root)["actions"][0]
        require(action["task"]==k and action["action"]=="integrate","out of order")
        self.resume(self.workers,self.hashes)
        if self.status[k]!="submitted":
            return False
        patch = self.results[k]
        require(digest(json.dumps(patch,sort_keys=True).encode())==self.hashes[k],"patch changed")
        for name in patch:
            path = safe(name,self.root)
            require(not path.exists() or (path.is_file() and path.stat().st_nlink==1),"linked file")
            require(self.baseline.get(name)==self.initial[k].get(name),"changed since assignment")
        # Stage every file before changing any target. A failed commit is left in
        # place for manual inspection: rolling back could overwrite a user's edit.
        staged = {}
        committed = False
        try:
            for name, value in patch.items():
                path = safe(name, self.root)
                path.parent.mkdir(parents=True, exist_ok=True)
                fd, temporary = tempfile.mkstemp(prefix=".forkwing-", dir=path.parent)
                staged[name] = Path(temporary)
                with os.fdopen(fd, "wb") as out:
                    out.write(value.encode("utf-8"))
                if name in self.baseline:
                    os.chmod(temporary, stat.S_IMODE(path.stat().st_mode))
            # Recheck the entire set after staging, before the first replacement.
            for name in patch:
                path = safe(name, self.root)
                require((path.is_file() and not path.is_symlink() and
                         path.stat().st_nlink == 1 and
                         digest(path.read_bytes()) == self.baseline[name])
                        if name in self.baseline else not path.exists(),
                        "replan changed file")
            for name in patch:
                path = safe(name, self.root)
                if name in self.baseline:
                    require(path.is_file() and not path.is_symlink() and
                            path.stat().st_nlink == 1 and
                            digest(path.read_bytes()) == self.baseline[name],
                            "replan changed file")
                    os.replace(staged[name], path)
                    committed = True
                else:
                    # link() fails if another writer has created the destination.
                    os.link(staged[name], path)
                    committed = True
                    staged[name].unlink()
            for name in patch:
                self.baseline[name] = digest(patch[name].encode("utf-8"))
        except Exception:
            if committed:
                self.move(k, "blocked", "partial integration requires inspection")
            raise
        finally:
            for temporary in staged.values():
                temporary.unlink(missing_ok=True)
        self.state.setdefault("integrated",[]).append(k)
        return True

    def verify(self,k,checks):
        require(self.status[k]=="submitted" and (not self.nodes[k]["writes"] or
                k in self.state.get("integrated",[])),"integration required")
        passed = all(checks.get(c) is True for c in self.nodes[k]["checks"])
        self.move(k,"verified" if passed else "failed","local checks")

    def checkpoint(self):
        """Return private state to a trusted caller. Patches stay outside the journal."""
        return copy.deepcopy(dict(schema_version=1,root=str(self.root),baseline=self.baseline,
                    initial=self.initial,attempt=self.attempt,workers=self.workers,
                    hashes=self.hashes,revisions=self.revisions,status=self.status.copy(),
                    starts=self.state.get("starts",0),integrated=self.state.get("integrated",[]),
                    quarantine=self.state.get("quarantine",[]),
                    retry_on_exit=self.state.get("retry_on_exit", []),
                    plan=digest(json.dumps(self.state["plan"],sort_keys=True).encode())))

    @classmethod
    def restore(cls,state,root,saved,workers,patches):
        saved = copy.deepcopy(saved)
        run = cls(state,root)
        require(saved["schema_version"]==1 and str(run.root)==saved["root"]
                and saved["plan"]==run.checkpoint()["plan"],"workspace or plan mismatch")
        for key in ("baseline","initial","attempt","workers","hashes","revisions"):
            setattr(run,key,saved[key].copy())
        run.status.clear()
        run.status.update(saved["status"])
        for key in ("starts","integrated","quarantine"):
            state[key] = saved[key]
        state["retry_on_exit"] = saved.get("retry_on_exit", [])
        run.results = {k:v.copy() for k,v in patches.items()}
        run.resume({k:digest(v.encode()) for k,v in workers.items()},
                   {k:digest(json.dumps(v,sort_keys=True).encode()) for k,v in patches.items()})
        return run

    def finish(self,checks):
        self.resume(self.workers,self.hashes)
        require(all(self.status.get(k)=="verified" for k in self.nodes),"unfinished work")
        self.state["final"] = bool(checks) and all(v is True for v in checks.values())
        return decide(self.state,self.root)
