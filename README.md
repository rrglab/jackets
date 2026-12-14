# Jackets — mandate and entitlement contracts

In-memory lifecycle for agent mandates, scoped tool entitlements, revocation and session fencing, plus admission evaluation against externally verified findings. Not an effect authorization gateway, identity provider or sandbox. The caller must independently authenticate issuers and verify evidence.

## Start here
Python 3.11+, from a clean checkout:
```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install pytest
python -m pytest -q
```

See [tests/](tests/) for runnable synthetic examples and [AGENTS.md](AGENTS.md) for the agent start. No production integrations. [RSAL 1.0](LICENSE), source-available.

## Licensing
Up to two commercial human users are free; from the third a commercial license is required. AI agents do not count. Prior MIT grants remain valid. [Paid subscriptions](https://github.com/rrglab/rrglab/blob/main/COMMERCIAL-SUBSCRIPTION-POLICY.txt).
