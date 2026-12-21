"""Extract a bounded diagnostic preview. Never infer test status from text."""
import argparse
from collections import deque
import re
import sys

from .contracts import require
from .handoff import encode

SIGNAL = re.compile(r"\b(?:fail(?:ed|ure|ures)?|error|panic|traceback|exception)\b|\b\w+(?:Error|Exception):", re.I)


def digest(stream, exit_code, max_bytes=4096):
    require(type(exit_code) is int and 0 <= exit_code <= 255, "invalid exit code")
    require(type(max_bytes) is int and max_bytes >= 256, "minimum size is 256 bytes")
    # Keep a rolling tail and earliest distinct positions with diagnostic markers.
    head, tail = [], deque()
    head_size = tail_size = total = count = 0
    while raw := stream.readline(max_bytes):
        total += len(raw)
        count += 1
        text = raw.decode("utf-8", "replace").rstrip("\r\n")
        size = len(encode(text)) + 1
        entry = (count, text, size)
        if head_size < max_bytes and SIGNAL.search(text):
            head.append(entry)
            head_size += size
        tail.append(entry)
        tail_size += size
        while len(tail) > 1 and tail_size - tail[0][2] >= max_bytes:
            tail_size -= tail.popleft()[2]

    result = dict(schema_version=1, exit_code=exit_code, input_bytes=total,
                  omitted_chunks=count, excerpts=[])
    space = max_bytes - len(encode(result)) - 1
    selected = {}
    # Reserve room for the end of the run even on a very long traceback.
    for entries, allowance in ((head, space // 2), (reversed(tail), space)):
        for index, text, size in entries:
            if index in selected:
                continue
            if size > min(space, allowance):
                continue
            selected[index] = text
            space -= size
            allowance -= size
    result["excerpts"] = [selected[i] for i in sorted(selected)]
    result["omitted_chunks"] = count - len(selected)
    return result


def failures_cli(argv):
    parser = argparse.ArgumentParser(prog="forkwing.py failures")
    parser.add_argument("--exit-code", type=int, required=True)
    parser.add_argument("--max-bytes", type=int, default=4096)
    args = parser.parse_args(argv)
    report = digest(sys.stdin.buffer, args.exit_code, args.max_bytes)
    sys.stdout.buffer.write(encode(report) + b"\n")
    return args.exit_code
