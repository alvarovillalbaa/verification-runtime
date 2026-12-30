# Bound verification JSON contract v1

Last updated: 2026-11-25

This is the wire contract for a bounded unsigned producer and independently
implemented consumers. verification-runtime owns request validation, registered
checker execution and evidence production. Consumers own semantic task mapping,
eligibility, accepted checker/configuration policy, trusted acceptance time and
replay rules. No new consumer-policy import is required.

## Request: verification-request/v1

The request is a native JSON object with **exactly** these fields:

| Field | Required value/type |
| --- | --- |
| schema | `verification-request/v1` |
| request_id | Nonempty UTF-8 string, nonempty after strip, at most 256 UTF-8 bytes; preserved verbatim. |
| issued_at | Native integer, not bool, at least zero. |
| expires_at | Native integer strictly greater than issued_at. |
| task | Nonempty JSON object; every field and nested value is bound, without producer-owned task semantics. |
| candidate | UTF-8 string. |
| reference | UTF-8 string or null. |
| checker | Registered identity `exact_match/v2` or `decimal_tolerance/v1`. |
| configuration | Exact match requires only `normalization` with value `strip` or `identity`. Decimal tolerance requires exactly `absolute` and `relative` as nonnegative bounded decimal strings. |

Unknown/missing request and configuration fields fail validation. Task content
is opaque to this producer: it neither selects a subset of task fields nor
silently drops unknown semantic fields. A consumer must map its own complete
canonical Task into this object and validate that mapping.

The canonical request is at most 65536 UTF-8 bytes. The CLI/raw JSON parser also
limits its complete input transport to 65536 bytes, including whitespace.
Those are separate limits; prettified transport can exceed the raw cap even
when its canonical representation would fit.

## Canonical JSON profile

Only exact native Python JSON values are admitted: dict with exact string keys,
list, str, int, finite float, bool and None. Subclasses, arbitrary objects,
tuples, nonfinite numbers, cycles and invalid UTF-8 strings are rejected before
serialization. Every dictionary key/string value must encode as strict UTF-8.

Canonical text is exactly:

```python
json.dumps(value, sort_keys=True, separators=(",", ":"),
           ensure_ascii=False, allow_nan=False)
```

JSON value depth is at most 64: the root is depth zero, and each dictionary
value or list element adds one. Dictionary keys do not add depth. A scalar or
empty container at depth 64 is valid; any value at depth 65 is invalid.
Standard-library JSON representation failures are rejected. This names a
specific Python JSON profile rather than asserting a universal cross-language
numeric canonicalization standard.

Duplicate object keys are invalid at every level, including keys equal after
JSON escape decoding. `read_json` rejects them before a dictionary can silently
replace one value with another. Nonstandard NaN/Infinity tokens, values that
decode to nonfinite floats, and nonzero literals that round to zero are
invalid. An integer token remains a Python integer, including inside the
opaque task object. [Worked numeric identity](theory.md#preserve-numeric-identities-before-hashing)

SHA-256 digests use canonical text encoded as UTF-8. Object ordering and outer
transport whitespace do not change a canonical digest. Native int versus float
representation, signed floating zero and Unicode text are preserved by the
declared profile; Unicode is not normalized. Embedded candidate/reference
strings retain their whitespace and raw UTF-8 identities.

## Evidence: verification-evidence/v1

The output object contains exactly:

| Field | Meaning |
| --- | --- |
| schema | `verification-evidence/v1` |
| request_id | Verbatim validated request identity. |
| request_sha256 | SHA-256 of the complete canonical request, including request ID, clocks, task, checker and configuration. |
| task_sha256 | SHA-256 of the full canonical task object. |
| candidate_sha256 | SHA-256 of original candidate UTF-8 bytes, before normalization. |
| reference_sha256 | SHA-256 of original reference UTF-8 bytes, or null when reference is null. |
| checker | The selected registered checker identity. |
| configuration_sha256 | SHA-256 of the complete canonical configuration. |
| completed_at | Native integer completion timestamp within the issued/expires interval, inclusive. |
| accepted | Strict native bool. |
| reason | Fixed diagnostic string from this checker. |

Digests are lowercase 64-character hexadecimal strings. Exact match compares
`candidate.strip() == reference.strip()` for strip normalization and exact
string equality for identity normalization. A null reference produces False
with `task has no expected answer`. Otherwise the reason is
`matched expected answer` or `did not match expected answer`. An empty reference
string is a supplied reference, distinct from null.

For a consumer independently replaying `strip`, `"\u0085blue\u0085"`
matches `"blue"`, and `"\ufeffblue"` fails. Python's strip rules apply
at both edges. Its whitespace set includes U+0085 and U+001C through
U+001F and excludes U+FEFF. Lab checks these rules against its JavaScript
scorers. Both require the complete evidence record and replay the Boolean
and its fixed diagnostic before passing a marker to Open Evals.
Lab's verdict replay (local Lab record `experiments/provided_output_comparison/README.md`) · Worked sliced example (local Lab record `experiments/sliced_model_comparison/README.md`)

### Decimal tolerance

Set the checker to `decimal_tolerance/v1` to compare scalar answers in the
same units as the reference. The reference must be a valid bounded decimal
string. A malformed candidate string produces `invalid_candidate_decimal`
evidence with its raw hash. The exact comparison computes the allowable error
as the maximum of the absolute tolerance and the relative tolerance times
the absolute value of the reference. With reference `100` and tolerances
`{"absolute":"0.05","relative":"0.001"}`, the limit is `0.1`. Candidate
`100.1` produces `within_tolerance`. Candidate `100.10000000000000001`
produces `outside_tolerance`, even though converting both candidates to
binary64 would yield the same value.

The bound envelope and the standalone decimal adapter share the same
arithmetic and diagnostics. The bound envelope also records the opaque task,
request ID and validity window. The original tolerance strings stay in the
configuration hash, so `0.05` and `0.050` have the same comparison meaning
and distinct configuration identities.
[Decimal grammar](../specs/decimal-tolerance-v1.md) · [Distillation policy](https://github.com/alvarovillalbaa/model-distillation/blob/main/docs/references/bound-verification.md#require-a-decimal-tolerance-contrast)

### Other checker versions

`exact_match/v1` and its historical result shape remain immutable. The new
checker identity covers explicitly configured normalization and the new request
transport. The separate integer_sort/v1 adapter retains its own documented
result/input interpretation. No old registry, dependency or source is rewritten.

## Native API and clocks

`verification_runtime.bound` exposes:

- `canonical_json(value) -> str` and `json_sha256(value) -> str`.
- `read_json(text) -> JSON value`, with transport bounds and duplicate-key rejection.
- `validate_request(request) -> dict`, returning a deep detached plain-JSON copy.
- `verify_request(request, *, completed_at=None) -> dict`.

With no supplied timestamp, verify_request reads current integer wall-clock
seconds before checker execution and rejects requests outside their validity
window. It reads the clock again after execution, records actual completion and
rejects a window that expired during the check. With completed_at supplied, that
explicit caller assertion is checked instead; the fixture does not attest time.
In both cases issued_at <= completed_at <= expires_at is required. No paid job,
code execution, provider access or network operation occurs.

The direct CLI accepts `--input FILE --output NEW_FILE [--completed-at INT]`.
It reads bounded UTF-8 input, validates/executes and exclusively creates the new
canonical JSON evidence file. It never overwrites an existing result. Exit
codes are 0 for accepted evidence, 1 for rejected evidence and 2 for invalid
input, clock failure or I/O failure.

## Trust and replay limits

These records bind concrete request inputs and claimed checker results. They
are unsigned assertions. Hash agreement cannot prove the author, authenticate
the producer, attest its clock or establish that arbitrary supplied evidence
was actually executed by this implementation.

A consumer must independently compare evidence against its pending request,
Task/response identities, allowed checker/configuration and trusted current
time. Request ID and request digest support batch duplicate rejection, but this
producer deliberately retains no global nonce store or cross-call once-only
acceptance state. Repeating a valid request is allowed here. These boundaries
must remain explicit in downstream preference construction and reports.
