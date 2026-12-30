# Exact matching and input identity

Last updated: 2026-11-16

## A versioned decision rule

`exact_match/v1` accepts a candidate exactly when the reference exists and
`candidate.strip() == reference.strip()`. Python's
[`str.strip`](https://docs.python.org/3/library/stdtypes.html#str.strip) removes
edge whitespace. Case, internal whitespace, numeric equivalence, and Unicode
canonical equivalence remain significant in this adapter.

For example, `" 4\n"` matches `"4"`; `"4.0"` does not. The strings `"é"` and
`"e\u0301"` can look alike while containing different code points. A missing
reference (`None`) is unknown ground truth and rejects. An explicitly empty
reference is known text, so an empty or whitespace-only candidate can match it.

## Why matching and hashing use different representations

The verdict uses stripped strings, while identity uses the original UTF-8 bytes:
`SHA256(candidate.encode("utf-8"))`. See Python's
[`hashlib` documentation](https://docs.python.org/3/library/hashlib.html).
Two accepted candidates can therefore have different hashes. Consumers can
detect that the exact response changed even when its normalized answer did not.

```python
from verification_runtime import verify_exact_match

result = verify_exact_match(subject_id="case", candidate=" 4\n", reference="4")
assert result.accepted
assert result.candidate_sha256 != result.reference_sha256
assert result.verifier == "exact_match/v1"
assert not verify_exact_match(subject_id="case", candidate="4", reference=None).accepted
```

[Contract tests](../../tests/unit/test_exact_match_contract.py) pin these
normalization and identity boundaries. The CLI separately returns `0` for
acceptance, `1` for a valid rejection, and `2` for malformed input or a read error;
[CLI tests](../../tests/integration/test_cli_contract.py) check all three outcomes.

### Preserve numeric identities before hashing

The bound request hashes the decoded canonical task. With the usual float
conversion, `2e-324` rounds to `0.0`; accepting the conversion would give
that literal and explicit zero the same task digest. The transport reader
checks the significand before accepting a zero result. `0E+400` is exact
zero. `3e-324` rounds to the smallest positive float, approximately
`4.94e-324`, and keeps a different digest.

The producer also preserves integer tokens exactly. An opaque task with
integer `9007199254740993` keeps that number throughout verification.
When a consumer assigns semantics to the task, its own number conversions
must preserve the fields it intends to bind.
Consumer example and replay (local Lab record `docs/results/2026/11-21/bound-task-numeric-identity.md`)

## Correctness has a scope

This adapter proves equality under one rule. It does not prove mathematical
equivalence, source support, program safety, teacher rights, or task quality.
Hashes bind inputs but do not authenticate who ran the verifier. A caller can
construct a result object, so a trusted execution boundary requires separate
provenance or attestation.

Changing normalization changes the rule; introduce a new verifier version and
retain old results. A future numeric or code adapter needs its own tolerances,
error/timeout behavior, tests, and explicit isolation contract.

## Compare decimals at an exact boundary

An approximate-answer checker needs a scale and a rule for the boundary.
For reference `100`, absolute tolerance `0.01` and relative tolerance
`0.001`, the allowed error is `max(0.01, 0.001 × 100) = 0.1`. The
candidate `100.1` is exactly on the boundary and passes. A candidate of
`100.10000000000000001` exceeds it by `10⁻¹⁷` and fails.

The verifier parses the decimal text as a rational. For example,
`100.1` becomes `1001/10`, so its distance from `100` is exactly `1/10`.
Binary floating point rounds both candidate strings above to the same
number before subtraction. Rational arithmetic preserves the difference
specified by the request. Tests also compare `100000000.00000000001` with
`100000000`. The true error is `10⁻¹¹`, so an absolute tolerance of
`10⁻¹²` rejects the candidate even though the two values round to the same
binary float.

The known reference sets the relative scale. At zero, the absolute
tolerance alone controls the verdict. A change in units requires rescaling
the absolute tolerance alongside the two values. For example, when both
values move from seconds to milliseconds, multiply the absolute tolerance
by 1,000 and leave the relative tolerance the same. Choose both tolerances
from the measurement or calculation requirements before looking at answers.
[Numeric contract](../specs/decimal-tolerance-v1.md) · [Boundary checks](../../tests/unit/test_numeric.py)
