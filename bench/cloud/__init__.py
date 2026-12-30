"""One ordered log survives changes of machine."""
import base64, hashlib, json, zlib

def pack(value):
    data = zlib.compress(json.dumps(value, sort_keys=True).encode(), 9)
    return hashlib.sha256(data).hexdigest() + '.' + base64.b64encode(data).decode()

def unpack(line):
    checksum, data = line.strip().split('.', 1)
    raw = base64.b64decode(data, validate=True)
    if hashlib.sha256(raw).hexdigest() != checksum:
        raise ValueError('damaged record')
    return json.loads(zlib.decompress(raw))

def failed_host(row):
    if 'standin' in row:
        # A recorded host error or timeout is a miss. Only interruptions get a retry.
        return row['exit'] in ('interrupted', 'launch failed') or row.get('interruption', False)
    # A measured timeout or an incomplete driver edit is a task miss.
    if 200 not in row.get('http', []) or any(code >= 500 for code in row['http']):
        return True
    if row['way'] in ('driver', 'alone', 'off') and row.get('calls') == row.get('uncounted'):
        return True
    if row['exit'] == 'timeout':
        return bool({'sandbox', 'host error'} & set(row.get('errors', [])))
    normal = row['exit'] == 0 or row['way'] == 'driver' and row['exit'] == 1
    return bool(row.get('errors')) or not normal

def comparisons(plan, rows):
    """Index counts attempts. Order identifies the same session on its one retry."""
    size = 3 if plan['suite'] == 'weak' else 2
    scored, retry = [], {}
    for i in range(0, len(rows), size):
        group = rows[i:i+size]
        start = group[0]['order']
        orders = list(range(start, start + size))
        if [r['order'] for r in group] != orders:
            raise ValueError('partial comparison')
        if start == len(scored):
            if plan['suite'] != 'smoke' and any(map(failed_host, group)):
                retry[start] = orders
        elif start not in retry:
            raise ValueError('unexpected retry')
        else:
            del retry[start]
        scored[start:start+size] = group
    return scored, [n for group in retry.values() for n in group]

def restore(plan, events):
    rows, clock, machine = [], None, None
    size = 3 if plan['suite'] == 'weak' else 2
    for i, event in enumerate(events):
        if event['plan'] != plan or event['seq'] != i:
            raise ValueError('different plan or missing record')
        if 'clock' in event:
            clock, machine = event['clock'], event['machine']
        wave = event.get('start', [])
        if len(wave) % size or (wave or 'finish' in event) and event['machine'] != machine:
            raise ValueError('partial comparison')
        for job in wave:
            if job['index'] != len(rows) or not clock or job['rate'] != clock or job['machine'] != machine:
                raise ValueError('wrong reservation')
            rows.append(dict(job, solved=False, exit='interrupted', errors=['interrupted'],
                             failed=None, broken=None, loaded=None, checked=None, tokens=None, seconds=None, usd=None))
        if 'reserved' in event and event['reserved'] != len(rows):
            raise ValueError('wrong reservation count')
        if 'finish' in event:
            row = event['finish']
            old = rows[row['index']]
            if (old['exit'] != 'interrupted' or row['exit'] == 'interrupted' or type(row['solved']) is not bool
                    or event['machine'] != old['machine'] or row['rate'] != clock
                    or any(row.get(k) != old.get(k) for k in ('model', 'without', 'think', 'standin'))
                    or 'seed' in old and row.get('seed') != old['seed']
                    or any(row[k] != old[k] for k in ('order', 'task', 'rep', 'host', 'way', 'slot', 'gpu', 'machine', 'rate'))):
                raise ValueError('foreign or duplicate finish')
            rows[row['index']] = row
    return rows
