# Synthetic local lab

Run `python3.11 bench/lab.py` from the repository root. The command creates temporary Git repositories and a Python virtual environment, evaluates a deliberately failing base and passing reference for each fixture, and writes `out/lab.json`. Evaluators live outside the candidate directories. No external service or network access is required.

CI needs Python 3.11 with `venv`, Git, and Node 22.18 or newer available on PATH. The results are synthetic fixture validation, not measurements of agent performance. The frontend runs TypeScript using Node type stripping, and the REST fixture exercises a WSGI application directly. The fixtures do not exercise a TypeScript compiler, a network server, or real concurrent changes. Recovery uses a controlled child exit after a persisted write and verifies a fresh process completes without duplicates.
