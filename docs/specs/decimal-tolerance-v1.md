# Decimal tolerance verification v1

`verification_runtime.numeric.verify_decimal(request)` verifies a scalar
answer in the same units as a supplied reference. The native API accepts a
JSON object with exactly these fields.

```json
{
  "schema": "decimal-tolerance-input/v1",
  "subject_id": "authored-decimal-boundary",
  "candidate": "100.1",
  "reference": "100",
  "configuration": {"absolute": "0.01", "relative": "0.001"}
}
```

`subject_id` is nonempty UTF-8 text of at most 256 bytes. Numbers are
ASCII decimal strings of at most 128 bytes. A decimal has an optional
minus sign, an integer part (`0` or a nonzero digit followed by digits),
an optional fraction with at least one digit after the point, and an
optional `e` or `E` exponent. The exponent allows an optional sign and
one to three digits with a value from −100 through 100. The grammar
requires the complete string, including its original spelling.

Both tolerance fields are required and nonnegative. The absolute tolerance
uses the reference's units. The relative tolerance is dimensionless.
The verifier accepts when the exact rational numbers satisfy
`abs(candidate - reference) <= max(absolute, relative * abs(reference))`.
The boundary is inclusive. The reference alone sets the relative scale.
[Worked examples](../references/theory.md#compare-decimals-at-an-exact-boundary)

The evidence has schema `decimal-tolerance-evidence/v1`, verifier
`decimal_tolerance/v1`, the subject and an `accepted` Boolean. The `reason`
is `within_tolerance`, `outside_tolerance` or `invalid_candidate_decimal`.
The evidence hashes the canonical request and configuration separately and
hashes each original UTF-8 operand string separately. Canonicalization sorts
keys and emits compact UTF-8 JSON without a newline. Requests are capped at
65,536 bytes as canonical UTF-8 JSON. An invalid reference, configuration,
request shape or non-text operand raises `ValueError`. Malformed candidate
text inside an otherwise valid request yields rejection with evidence.

Run `python3 -B -m verification_runtime.numeric REQUEST.json` to read a
bounded UTF-8 JSON file with unique object keys. The CLI also limits raw
input to 65,536 bytes. It prints one evidence record on accepted (exit 0)
or rejected (exit 1) answers. Invalid request or I/O errors exit 2 with
a diagnostic on stderr. Consumers choose units and tolerances before
comparison. Evidence is unsigned and identifies the request used by the
local verifier.
Lab fixture and acceptance (local Lab record `docs/results/2026/11-20/decimal-verification.md`)

For preference datasets, the [bound JSON envelope](../references/bound-verification-v1.md#decimal-tolerance)
uses the same comparison with an opaque task and a request validity window.
The consumer chooses the tolerance and can replay both teacher answers.
[Numeric preference theory](https://github.com/alvarovillalbaa/model-distillation/blob/main/docs/references/theory.md#why-both-numeric-answers-need-verification)
