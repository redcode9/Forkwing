"""Optional offline validation of declared independent activation observations."""
from .compare import EXPECTED, preflight as compare_preflight

FIELDS = ('host', 'model', 'tools', 'effort', 'edition', 'tag', 'revision', 'skills', 'review_steps')


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _list(value):
    return (isinstance(value, list) and bool(value) and all(_text(x) for x in value)
            and len(value) == len(set(value)))


def preflight(manifest, frozen, observed):
    """Reject mismatched declarations; references and verification claims are not authenticated."""
    if not isinstance(frozen, dict) or not isinstance(observed, dict) or set(observed) != set(EXPECTED):
        raise ValueError('missing frozen configuration or arms')
    if any(not isinstance(observed[a], dict) for a in EXPECTED):
        raise ValueError('invalid observation')
    try:
        compare_preflight(manifest, {a: observed[a]['skills'] for a in EXPECTED},
                          {a: observed[a]['revision'] for a in EXPECTED})
        if manifest['arms']['D']['revision'] != manifest['arms']['E']['revision']:
            raise ValueError('generic and adaptive revisions differ')
        if (not all(_text(frozen[k]) for k in ('host', 'model', 'effort'))
                or not _list(frozen['tools']) or not _list(frozen['review_steps'])
                or frozen['host'] != manifest['host'] or frozen['model'] != manifest['model']):
            raise ValueError('invalid common configuration')
        for field in ('editions', 'tags'):
            if not isinstance(frozen[field], dict) or set(frozen[field]) != set(EXPECTED) or not all(_text(v) for v in frozen[field].values()):
                raise ValueError('missing frozen ' + field)
        for a, record in observed.items():
            arm = manifest['arms'][a]
            if arm.get('tag', frozen['tags'][a]) != frozen['tags'][a]:
                raise ValueError('manifest tag mismatch: ' + a)
            if arm.get('name') != frozen['editions'][a]:
                raise ValueError('manifest edition mismatch: ' + a)
            if any(record[k] != frozen[k] for k in ('host', 'model', 'tools', 'effort', 'review_steps')):
                raise ValueError('common configuration mismatch: ' + a)
            if (record['edition'] != frozen['editions'][a] or record['tag'] != frozen['tags'][a]
                    or record['tag_revision'] != record['revision']):
                raise ValueError('edition or tag mismatch: ' + a)
            evidence = record['evidence']
            if not isinstance(evidence, dict) or set(evidence) != set(FIELDS):
                raise ValueError('missing evidence: ' + a)
            for field in FIELDS:
                proof = evidence[field]
                if (not isinstance(proof, dict) or not _text(proof.get('reference'))
                        or proof.get('independently_verified') is not True):
                    raise ValueError('unverified evidence: ' + a + ' ' + field)
    except (KeyError, TypeError) as exc:
        raise ValueError('missing or invalid preflight data') from exc
