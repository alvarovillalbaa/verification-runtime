# Bound JSON verification producer checks

Last updated: 2026-11-16

The additive bound module implements verification-request/v1,
verification-evidence/v1 and exact_match/v2 under the
[canonical wire contract](../../../references/bound-verification-v1.md).
It changes no existing Python source, test, dependency or package version bytes.

## Executed checks

From verification-runtime:

```sh
PYTHONPATH=src python3 -B -m unittest discover -s tests/unit -p 'test_bound.py' -v
PYTHONPATH=src python3 -B -m unittest discover -s tests/adversarial -p 'test_bound_requests.py' -v
git diff --check
```

Observed: 14 unit tests and 12 adversarial tests passed. Independent SHA
references cover the complete request, full nested task, configuration, raw
candidate and raw reference. Valid mutations to nonce/clocks/task metadata or
raw text change the complete request digest. Both actual normalization modes,
missing/empty references, fixture clocks and deep ownership are exercised.

Malformed cases cover missing/unknown fields, unregistered checkers, ignored
configuration options, duplicate keys at every JSON level, nonfinite/native-type
errors, invalid UTF-8, cycles, native integer clocks and byte/depth boundaries.
Depth 64 accepts scalar/container values and depth 65 rejects. Expired/future
requests fail before checker execution; default-clock expiry during the check
also rejects. CLI tests prove accepted/rejected/error status and preservation
of an existing evidence file.

## Boundaries

Producer checks establish request/result input binding and declared execution
semantics. They do not authenticate evidence, sign execution, enforce a consumer
policy, prove a trusted clock or provide global replay protection. Repeated
requests are allowed by design; consumer trusted-time and batch acceptance are
separate responsibilities.

These source checks used only Python's standard library. No dependency
installation, wheel build, network, provider, model, GPU or code sandbox operation
occurred.
At that stage Storage Guard blocked builds/fresh installs, and no exception was
assumed. Subsequent offline acceptance under an explicit task exception verified
the locked five-module producer wheel, fresh isolated installation and an actual
JSON handoff to a separate consumer with the declared old three-module runtime.
[Lab's installed report](../../../../../lab/docs/results/2026/11-16/rl-installed-acceptance.md)
and [receipt](../../../../../lab/docs/results/2026/11-16/rl-installed-acceptance-v1.json)
own that evidence. Normal Git-URL resolution, publication, pin changes and
authenticated execution are not established. Lab also owns the separate
mutation/replay study; existing source locks and historical JSON receipts retain
their old bytes.
