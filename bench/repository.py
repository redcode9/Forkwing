"""Quick repository scan benchmark: python3.11 bench/repository.py."""
import importlib.util
from pathlib import Path
from time import perf_counter

root = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('repository', root / 'skills/forkwing/scripts/core/repository.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
start = perf_counter()
result = module.repository_map({'root': str(root)})
print(f"scan: {len(result['files'])} files in {perf_counter() - start:.4f}s (truncated={result['truncated']})")
