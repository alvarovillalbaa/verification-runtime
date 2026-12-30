# Verification execution contract

Last updated: 2026-11-17

Exact-match v1 is implemented over supplied text. It returns a frozen result with
subject identity, raw candidate/reference hashes, verdict, versioned verifier
identity and diagnostic reason. The additive integer_sort/v1 adapter checks
bounded sorting outputs. The original exact-match source/CLI and tests remain
byte-identical; broader adapters below remain planned.

The later additive [calculator trace contract](calculator-trace-v1.md)
executes four bounded integer operations and separates local step validity,
complete process validity and final correctness. Its
A20 acceptance (local Lab record `docs/results/2026/11-17/process-supervision-study.md`)
passes 67 installed component tests, actual independent consumers and the
source/repeat/installed learning comparison. General symbolic math, code sandbox
and other broader adapters remain planned; old contracts and metadata are unchanged.

## Versioned JSON request/evidence transport

The additive `verification_runtime.bound` module implements
`verification-request/v1`, `verification-evidence/v1` and the registered
`exact_match/v2` and `decimal_tolerance/v1` checkers. The [wire reference](../references/bound-verification-v1.md)
owns exact field sets, canonical JSON, resource bounds and time-window rules.
It binds the full opaque task object and request/configuration, preserving raw
candidate/reference UTF-8 identities before normalization.

The producer implements strip/identity comparison and bounded exact decimal
comparison. It checks the time window before executing either checker.
Consumer eligibility, semantic task ownership,
policy, trusted current time and replay acceptance remain outside this module.
Evidence is unsigned; no authentication or signed execution is added. Existing
exact_match/v1 and integer_sort/v1 sources, tests and package metadata are
preserved. New source consumers select a new complete file-set lock.

## Integer sorting contract

`verification_runtime.sorting.verify_integer_sort(*, subject_id, candidate,
input_json)` returns the existing frozen `VerificationResult` with verifier
`integer_sort/v1`. No sibling imports, dependencies, code execution or network
operations are required.

`input_json` and candidate output represent JSON arrays containing at most 128
items, each an exact integer in [-2^63, 2^63-1]. Python booleans, floating-point
JSON numbers, strings, objects, nested arrays, NaN and infinities are invalid.
Source and accepted candidate texts are each at most 8192 UTF-8 bytes.

Success requires both nondecreasing candidate order and equality of input/output
multisets. Empty input with empty output succeeds. Empty output for nonempty
input fails. Duplicates and negative values are preserved. Parsing is JSON-only;
candidate text is never evaluated or executed.

`candidate_sha256` hashes the original candidate UTF-8 bytes, including raw
whitespace; `reference_sha256` hashes the original input-array JSON bytes.
Those hashes bind concrete texts. They do not cover a complete task/configuration,
attest trusted execution, or select reward/evaluation policy.

The subject must be a nonempty UTF-8 string and is preserved verbatim. Invalid
subjects/source tasks raise `ValueError`. Malformed, out-of-domain or oversized
textual candidates return accepted=False and retain both raw input identities.
The invalid-candidate diagnostic is the fixed string
`candidate is not a bounded integer array`; valid arrays can instead fail the
explicit order or multiset checks. Non-string/unencodable values raise
`ValueError` because an original UTF-8 identity cannot be produced.

Oversized candidate text is hashed in chunks and rejected without JSON parsing.
Hashing still reads all supplied text; this is not a wall-time isolation policy.
The direct module CLI accepts a JSON payload file with `subject_id`, `candidate`
and `input_json` keys, prints the result as JSON, and returns 0/1/2 for
accepted/rejected/invalid input. The CLI payload file itself is a caller-supplied
local artifact; no implicit artifact fetching is implemented.

## Decimal tolerance contract

The [decimal tolerance adapter](decimal-tolerance-v1.md) implements bounded
scalar comparison using exact rational arithmetic and records the selected
tolerances in the request identity.

## Planned adapter contract

A broader adapter accepts immutable task/candidate artifacts, an exact verifier
implementation/configuration and explicit resource/isolation policy. It emits
input/output identities, verdict or error/timeout, diagnostics and observation
coverage. Unavailable measurements stay unknown. Code execution requires an
explicitly selected sandbox and limits; it must never run as an implicit side
effect of importing or validating a record.

- [ ] Add bounded JSON Schema, symbolic math, code, environment and source-span adapters individually.
- [ ] Define adapter-specific configuration/version and error/timeout results before implementation.
- [ ] Validate each adapter independently, including malformed input and isolation failure.
- [ ] Add optional consumers for Open Evals, RL reward mapping and research-controller.

Open Evals owns evaluation catalogues, composition, scores and gates.
Distillation owns teacher eligibility and preference policy. RL trainers map
objective results into rewards. This package owns none of those policies.

## Local installed acceptance

The exact five-module producer snapshot passed an offline wheel build, fresh
isolated native/CLI checks and 43 installed tests. Its JSON evidence was consumed
by model-distillation in a separate environment with only the declared old
three-module verification-runtime dependency. The canonical
Lab report (local Lab record `docs/results/2026/11-16/rl-installed-acceptance.md`)
and receipt (local Lab record `docs/results/2026/11-16/rl-installed-acceptance-v1.json`)
record five staged wheels, four fresh environments and 122 tests across all
selected components. The approved storage exception covered that bounded local
acceptance. Normal Git-URL resolution, publication and composition pin changes
remain outside the proof; unsigned-evidence limits are unchanged.
