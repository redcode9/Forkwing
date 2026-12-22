import json
from pathlib import Path
import unittest
from bench.activation import preflight
from bench.compare import EXPECTED


def fixture():
    m = json.loads((Path(__file__).resolve().parents[2] / 'bench/manifests/compare.json').read_text())
    m.update(host='test-host', model='test-model', limits=dict(seconds=1, tokens=1, cost=1))
    for a in EXPECTED:
        m['arms'][a]['revision'] = 'a' * 40
    frozen = dict(host='test-host', model='test-model', tools=['read', 'write'], effort='medium',
                  editions={a: m['arms'][a]['name'] for a in EXPECTED},
                  tags={a: m['arms'][a].get('tag', 'v1') for a in EXPECTED}, review_steps=['inspect diff', 'run checks'])
    observed = {a: dict(host=frozen['host'], model=frozen['model'], tools=frozen['tools'][:],
                        effort=frozen['effort'], edition=frozen['editions'][a], tag=frozen['tags'][a],
                        tag_revision='a' * 40, revision='a' * 40, skills=EXPECTED[a][:],
                        review_steps=frozen['review_steps'][:], evidence={k: {'reference': 'record-' + a + '-' + k, 'independently_verified': True}
                                  for k in ('host', 'model', 'tools', 'effort', 'edition', 'tag',
                                            'revision', 'skills', 'review_steps')})
                for a in EXPECTED}
    return m, frozen, observed


class ActivationTest(unittest.TestCase):
    def test_valid(self):
        preflight(*fixture())

    def test_rejects_mismatches(self):
        for field, value in [('host','other'), ('model','other'), ('tools',['read']),
                             ('effort','low'), ('edition','misleading'), ('tag','v2'),
                             ('tag_revision','b'*40), ('revision','b'*40),
                             ('skills',['extra']), ('review_steps',[]), ('evidence','')]:
            with self.subTest(field=field):
                m, f, o = fixture()
                o['B'][field] = value
                with self.assertRaises(ValueError):
                    preflight(m, f, o)

    def test_forkwing_revision_and_missing_evidence(self):
        m, f, o = fixture()
        m['arms']['D']['revision'] = o['D']['revision'] = o['D']['tag_revision'] = 'b'*40
        with self.assertRaises(ValueError):
            preflight(m, f, o)
        m, f, o = fixture()
        del o['A']['evidence']
        with self.assertRaises(ValueError):
            preflight(m, f, o)

    def test_unverified_and_extra_arm(self):
        m, f, o = fixture()
        o['C']['evidence']['tag']['independently_verified'] = False
        with self.assertRaises(ValueError):
            preflight(m, f, o)
        m, f, o = fixture()
        o['extra'] = o['A']
        with self.assertRaises(ValueError):
            preflight(m, f, o)

    def test_consistent_observations_cannot_change_manifest_tag(self):
        manifest, frozen, observed = fixture()
        frozen['tags']['B'] = observed['B']['tag'] = 'v9.9.9'
        with self.assertRaises(ValueError):
            preflight(manifest, frozen, observed)
