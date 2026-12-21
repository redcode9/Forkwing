"""Measure UTF-8 transfer volume on two declared synthetic workloads."""
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"skills/forkwing/scripts"))
from core.failures import digest
from core.handoff import handoff, encode


def compare(raw, result):
    size = len(encode(result)) + 1
    if size >= len(raw):
        raise ValueError("no byte reduction on benchmark fixture")
    return dict(before=len(raw), after=size, reduction_pct=round(100*(1-size/len(raw)), 2))


def main():
    state = json.loads((ROOT/"tests/fixtures/state.json").read_text())
    packet = handoff(state)
    node = next(n for n in state["plan"]["nodes"] if n["id"] == packet["task"])
    if any(packet[k] != node[k] for k in ("reads","writes","checks","resources","risk")):
        raise ValueError("lost task scope")
    raw = "".join(f"test_{i:04d} ... ok\n" for i in range(1000)).encode()
    raw += b"FAIL: test_permissions\nAssertionError: expected 403\nFAILED (failures=1)\n"
    preview = digest(io.BytesIO(raw), 1)
    if "FAIL: test_permissions" not in preview["excerpts"] or preview["exit_code"] != 1:
        raise ValueError("lost failure")
    report = dict(schema_version=1, synthetic=True, unit="UTF-8 bytes",
                  full_state_vs_handoff=compare(encode(state)+b"\n", packet),
                  full_log_vs_preview=compare(raw, preview))
    out = ROOT/"out"
    out.mkdir(exist_ok=True)
    (out/"compact.json").write_bytes(encode(report)+b"\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
