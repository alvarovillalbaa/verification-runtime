# verification-runtime

<!-- project-family:start -->
> **Project family:** [AI Research Lab](https://github.com/alvarovillalbaa#ai-research-lab) · **Area:** Verification
<!-- project-family:end -->

Last updated: 2026-12-30

Run objective verification independently of a training pipeline or evaluation platform.

**Implemented scope:** a standard-library Python 3.11+ package and CLI for exact-match
text verification with subject, candidate and reference identities, complete
JSON request/evidence binding, bounded integer-array sorting, calculator traces
and exact decimal tolerance comparison. Code sandbox,
symbolic math, JSON Schema, environment-success and citation execution are planned
adapters. This extraction does not claim those engines exist.

[2027 implementation plan and acceptance tests](docs/roadmap/2027.md)

The exact local candidate passed an offline wheel build, fresh isolated
native/console checks and 43 installed tests. The canonical
Lab acceptance report (local Lab record `docs/results/2026/11-16/rl-installed-acceptance.md`)
and receipt (local Lab record `docs/results/2026/11-16/rl-installed-acceptance-v1.json`)
record five wheels, four fresh environments and 122 tests in total. The new
producer contains five runtime modules; the separate consumer uses its declared
old three-module runtime and accepts the producer's JSON evidence. Wheels were
explicitly staged with --no-deps under the approved storage exception. No normal
Git-URL dependency resolution, publication or composition-pin update is claimed.

The original strict JSON producer and sorting additions are retained as a
source patch against the Verification Runtime base in the study lock. That base
also supplies the consumer's three-module legacy dependency.
[Retained producer source patch](docs/provenance/verification-binding-v1.patch)

The later additive [calculator-trace adapter](docs/specs/calculator-trace-v1.md)
checks bounded registered arithmetic, local steps and final answers separately.
Its own A20 result and acceptance (local Lab record `docs/results/2026/11-17/process-supervision-study.md`)
passed all 67 current component tests, independent API/CLI consumers, actual
learning/source repeat/installed equality and model/byte readback. All owned
roots are removed. Older receipts retain their earlier five-module scope.
The first package-check harness failure and corrected v2 attempt are preserved;
component wheel bytes were unchanged by that tool correction.

```sh
PYTHONPATH=src python3.11 -B examples/calculator_trace.py
PYTHONPATH=src python3.11 -B -m verification_runtime.calculator --input examples/calculator-trace.json
```

The JSON example intentionally reaches a correct answer through invalid steps
and returns exit 1 with evidence. Read [the explanation](docs/references/calculator-trace.md)
for local versus complete-path validity and unsigned identity limits. This
contract does not migrate the separate exact_match/v2 dataset consumer.

## Independent use

Read [exact matching and input identity](docs/references/theory.md) to understand
normalization, hashes, and missing references. [Tests](tests/README.md) map these
rules to executable checks and identify the separate sorting/binding suites.

```sh
python3 -m pip install .
verification-runtime examples/exact-match.json
python3 examples/quickstart.py
```

`verify_exact_match(subject_id=..., candidate=..., reference=...)` compares
stripped strings using `exact_match/v1`. Results retain SHA-256 of the original
UTF-8 candidate/reference bytes. Missing references fail verification. The CLI
returns 0 for accepted, 1 for rejected, and 2 for invalid input.

## Complete JSON request binding

The additive `verification_runtime.bound` module validates a complete versioned
JSON request and runs `exact_match/v2` with explicit `strip` or `identity`
normalization, or `decimal_tolerance/v1` with explicit absolute and relative
tolerances. It produces unsigned evidence binding the
whole request, full opaque task object, checker configuration and raw
candidate/reference bytes. It checks the request's time window before execution
and records completion within that window. The original exact_match/v1 adapter
remains byte-identical.

```python
from verification_runtime.bound import read_json, verify_request

# This is an authored timestamp fixture, not a trusted-time attestation.
with open("examples/bound-exact-match.json", encoding="utf-8") as handle:
    request = read_json(handle.read())
evidence = verify_request(request, completed_at=150)
assert evidence["accepted"] and evidence["checker"] == "exact_match/v2"
```

```sh
PYTHONPATH=src python3 -B -m verification_runtime.bound --input examples/bound-exact-match.json --output /tmp/new-bound-evidence.json --completed-at 150
```

The output path must be new. Production callers can omit the fixture timestamp
to use the current clock. JSON transport rejects duplicate keys, nonfinite
numbers, unsupported native types and unknown request/configuration fields.
Requests are capped at 65536 UTF-8 bytes, request IDs at 256 bytes and JSON value
depth at 64. The [exact wire contract](docs/references/bound-verification-v1.md)
owns schema, canonicalization, limits and clock semantics.

Consumers still enforce their accepted checker/configuration policy, semantic
task mapping, trusted current time and batch replay rules. These hashes and
timestamps are unsigned producer assertions; they do not authenticate a caller
or provide global one-time acceptance. No implicit code execution, network or
shared consumer-policy dependency is introduced.

## Strict integer sorting

The additional adapter is a direct submodule API. Existing exact-match imports,
CLI and source files remain unchanged:

```python
from verification_runtime.sorting import verify_integer_sort

result = verify_integer_sort(
    subject_id="example", candidate="[-2, -2, 0, 3]", input_json="[3, -2, 0, -2]",
)
assert result.accepted and result.verifier == "integer_sort/v1"
```

```sh
PYTHONPATH=src python3 -B -m verification_runtime.sorting examples/integer-sort.json
```

Both texts must describe JSON arrays of at most 128 signed 64-bit integers;
booleans, floats and nonstandard numeric constants are rejected. Each accepted
input/output text is at most 8192 UTF-8 bytes. Success requires nondecreasing
order **and** exact preservation of the input multiset. Empty output solves
only empty input. Duplicates and negative values retain their multiplicities.

Results bind the original UTF-8 candidate bytes and original input-array JSON
bytes. In this adapter, `reference_sha256` identifies `input_json`, not a
precomputed sorted answer. Consumers must check the versioned verifier identity
before interpreting fields. A malformed, out-of-domain or oversized textual
candidate returns a bound rejection. Invalid source tasks/subjects raise
`ValueError`; non-string or unencodable text also raises because it has no
original UTF-8 identity. CLI exit codes remain 0/1/2 for accept/reject/error.

This checks a finite sorting property. It does not execute output as code,
assign RL reward, implement JSON Schema or certify a general task-success
verifier. See [sorting verification evidence](docs/results/2026/11-16/integer-sort.md).

## Decimal answers

Use `python3 -B -m verification_runtime.numeric REQUEST.json` to compare
an authored decimal answer with a reference and explicit absolute and relative
tolerances. The API returns the verdict and hashes for the request, configuration
and original operand strings. [Numeric contract](docs/specs/decimal-tolerance-v1.md) · [Worked boundary example](docs/references/theory.md#compare-decimals-at-an-exact-boundary)

The verifier does not know about teachers, licenses, preference pairs or reward
policy. Model-distillation checks eligibility and binds results to its task and
response before constructing data. Open Evals retains evaluator definitions,
composition, scoring, runs and gates; an adapter can consume these results.

[Specification](docs/specs/README.md) · [Source lineage](docs/provenance/lineage.json)

MIT covers authored code/docs. No sibling checkout, GPU, service, database or
account is required. Input hashes provide binding, not signed execution
attestation or proof that a caller-supplied result was produced by trusted code.

[References](REFERENCES.md) · [Sources](SOURCES.md) · [Evidence limits](GAPS.md)
