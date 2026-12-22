"""Trusted adapter example. Exercise passing and failing paths with one typo fix."""
import json
from pathlib import Path
import sys

request = json.load(sys.stdin)
patch = {}
if request['prompt'] == 'Fix the greeting typo.':
    patch['cli.py'] = Path('cli.py').read_text().replace('Helo', 'Hello')
print(json.dumps(dict(patch=patch, tokens=0, cost=0)))
