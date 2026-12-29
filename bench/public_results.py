"""Generate a portable snapshot of the local synthetic benchmarks."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    for script in ('compact.py', 'latency.py', 'lab.py'):
        subprocess.run([sys.executable, str(ROOT / 'bench' / script)], cwd=ROOT, check=True)
    def read(name):
        return json.loads((ROOT / 'out' / (name + '.json')).read_text())
    compact, latency, lab = (read(name) for name in ('compact', 'latency', 'lab'))
    results = {
        'schema_version': 1,
        'compact': {'synthetic': True, 'unit': compact['unit'],
                    'full_state_vs_handoff': compact['full_state_vs_handoff'],
                    'full_log_vs_preview': compact['full_log_vs_preview']},
        'latency': {'synthetic_inputs': True, 'unit': 'milliseconds',
                    'measurements': {name: {key: round(value, 4) if isinstance(value, float) else value
                                             for key, value in record.items() if key in ('n', 'median_ms', 'p95_ms')}
                                     for name, record in latency['measurements'].items()}},
        'lab': {'synthetic': True, 'projects': len(lab['results']),
                'base_failed': sum(row['base'] == 'failed' for row in lab['results']),
                'reference_passed': sum(row['reference'] == 'passed' for row in lab['results'])},
    }
    (ROOT / 'docs/older/results.json').write_text(json.dumps(results, indent=2, sort_keys=True) + '\n')


if __name__ == '__main__':
    main()
