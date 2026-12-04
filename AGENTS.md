# Agent entry point — jackets

`product/` and `runtime/` contain the in-memory mandate, entitlement and fencing contracts. `tests/` contains complete runnable examples. Read [README.md](README.md) for project scope.

## Verify locally

Use Python 3.11+ from a clean checkout. Run only the fixture commands below; report the exact revision, results and any skips.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install pytest
python -m pytest -q
```

## Boundaries

Use synthetic scopes and evidence only. Model revocation explicitly. A favorable admission result does not authenticate a subject or authorize an external effect.
