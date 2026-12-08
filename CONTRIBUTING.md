# Contributing to ScanWitness

Thank you for helping improve a Lavaflows open-source project.

## Before opening a change

1. Search existing issues and open a focused issue for behavioral changes.
2. Keep unrelated refactors out of the same pull request.
3. Do not commit proprietary scans, customer names, machine paths, credentials,
   or reports you are not allowed to publish.
4. For new KPI behavior, prefer an external plugin first. Propose a built-in KPI
   only when it is broadly applicable and has a defensible definition.

## Development

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -e ".[dev,robot]"
ruff check .
pytest
python -m build
twine check dist/*
```

Pull requests should include tests, update user-facing documentation, and state
the coordinate units and assumptions behind numerical examples.

By submitting a contribution, you agree that it is licensed under Apache-2.0.
