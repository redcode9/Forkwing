"""Leave a part of the account's limits to the person who also works with it."""
import json
from pathlib import Path
import time

FIVE_HOURS, WEEK, LAST_DAY = .7, .4, .8  # what is left of a week is lost at its end, so its last 36 hours allow more


def used(folder):
    """The newest shares of both limits that any of our sessions under this folder has seen."""
    files = sorted(Path(folder).glob('*/*.out'), key=lambda p: p.stat().st_mtime)[-8:]
    newest = (0, {})
    for path in files:
        for line in path.read_text(errors='replace').splitlines():
            if '"rate_limit_event"' in line:
                try:
                    windows = json.loads(line)['rate_limit_info'].get('unifiedWindows')
                except (ValueError, KeyError):
                    continue
                if windows and path.stat().st_mtime >= newest[0]:
                    newest = path.stat().st_mtime, windows
    now = time.time()
    return {k: (v.get('utilization') or 0, v['resetsAt']) for k, v in newest[1].items() if v['resetsAt'] > now}


def most(name, until):
    if name != 'seven_day':
        return FIVE_HOURS
    return LAST_DAY if until - time.time() < 36 * 3600 else WEEK


def wait(folder):
    told = None
    while True:
        full = [until if name != 'seven_day' or most(name, until) == LAST_DAY else until - 36 * 3600
                for name, (share, until) in used(folder).items() if share >= most(name, until)]
        if not full:
            return
        if told != max(full):
            print('leaves the rest of the limit to the user until', time.strftime('%d %b %H:%M', time.localtime(max(full))), flush=True)
        told = max(full)
        time.sleep(max(60, told + 120 - time.time()))
