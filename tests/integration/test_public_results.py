import json
import unittest
from pathlib import Path


class PublicResults(unittest.TestCase):
    def test_published_results_have_aggregate_evidence(self):
        root = Path(__file__).resolve().parents[2]
        result = json.loads((root / 'docs/older/results.json').read_text())
        assert result['schema_version'] == 1
        assert result['compact']['synthetic'] is True
        for name in ('full_state_vs_handoff', 'full_log_vs_preview'):
            item = result['compact'][name]
            assert 0 < item['after'] < item['before']
        assert result['lab'] == {'synthetic': True, 'projects': 8, 'base_failed': 8, 'reference_passed': 8}
        for name, item in result['latency']['measurements'].items():
            assert item['n'] == (20 if name.endswith('_process') else 200)
            assert 0 < item['median_ms'] <= item['p95_ms']
