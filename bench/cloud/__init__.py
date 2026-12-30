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
        if 'finish' in event:
            row = event['finish']
            old = rows[row['index']]
            if (old['exit'] != 'interrupted' or row['exit'] == 'interrupted' or type(row['solved']) is not bool
                    or event['machine'] != old['machine'] or row['rate'] != clock
                    or any(row[k] != old[k] for k in ('task', 'rep', 'host', 'way', 'slot', 'gpu', 'machine', 'rate'))):
                raise ValueError('foreign or duplicate finish')
            rows[row['index']] = row
    return rows
