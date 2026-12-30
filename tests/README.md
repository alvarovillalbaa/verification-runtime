# Verifier tests

Last updated: 2026-11-17

From this checkout, without installing dependencies:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Requires Python 3.11+. `unit/` uses T1 pure inputs for edge-only whitespace
normalization, case/internal whitespace/numeric/Unicode differences, empty versus
missing references, UTF-8 hashes, and subject validation. `integration/` uses
T2 authored temporary JSON files to distinguish CLI exit 0 (accept), 1 (reject),
and 2 (invalid/read error), and removes its files after each test.

The existing root module remains in place and uses T1 values. New module
docstrings declare tiers; select a lane with unittest's `-s`. No code candidates
are executed and no database, network, or production data is involved.
[Theory](../docs/references/theory.md) explains matching versus byte identity.

The new quality tests cover exact-match v1. Existing local sorting and complete
request-binding unit tests are also discovered by the command above. Run their
separate defensive tests with:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -m unittest discover -s tests/adversarial -v
```

The [wire contract](../docs/references/bound-verification-v1.md) documents the
complete request/evidence path; these additions preserve its source and tests.
Planned adapters, signed
execution provenance, remote trust, package installation, resource isolation,
and scientific task validity remain unverified.

## Calculator traces

The additive calculator suite has ten T1 native checks in
`unit/test_calculator.py` and four T2 real CLI/publication checks in
`integration/test_calculator_cli.py`. These cover all registered arithmetic,
complete identities, cancelling errors, redundant valid steps, local versus
global validity, strict types/bounds and publication refusal/cleanup. Run each
with the existing explicit source path and a matching unittest filename pattern.

The calculator subprocess follows the package imported by the test process.
In a wheel test, it therefore uses the installed calculator even when the
test files were copied out of the checkout. Installed CLI verification (local Lab record `docs/results/2026/11-21/dpo-scaled-gradient.md`)

The later A20 acceptance (local Lab record `docs/results/2026/11-17/process-supervision-study.md`)
passed all 67 current component tests in a fresh isolated installation, including
the earlier quality tests. That separate receipt supplies installed proof for
the exact six-module candidate; it does not implement the broader planned engines.

## Decimal answers

`unit/test_numeric.py` uses T1 decimal strings for exact boundary, sign,
zero-reference, grammar and evidence-identity checks. The Lab integration
uses T2 request files and exercises both CLI entry points, including rejected
answers and invalid requests.
[Worked example](../docs/references/theory.md#compare-decimals-at-an-exact-boundary) · Lab CLI tests (local Lab record `tests/integration/test_decimal_verification.py`)
