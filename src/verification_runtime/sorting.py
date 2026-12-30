"""Bounded integer sorting verification without executing candidate code.

The result binds the raw output text and raw input-array JSON bytes. These
identities do not attest execution, bind a full task/configuration, or choose
the reward assigned by a consumer.
"""

import argparse
from collections import Counter
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import sys

from .verification import VerificationResult


VERIFIER = "integer_sort/v1"
MAX_TEXT_BYTES = 8192
MAX_ITEMS = 128
MIN_INTEGER = -(2**63)
MAX_INTEGER = 2**63 - 1
INVALID_CANDIDATE_REASON = "candidate is not a bounded integer array"


def _identity(text, field):
    if not isinstance(text, str):
        raise ValueError(f"{field} must be a UTF-8 string")
    digest = sha256()
    size = 0
    try:
        # An oversized candidate is still bound without allocating its entire
        # encoded copy or attempting to parse an unbounded JSON document.
        for start in range(0, len(text), 4096):
            chunk = text[start:start + 4096].encode("utf-8")
            digest.update(chunk)
            size += len(chunk)
    except UnicodeEncodeError as exc:
        raise ValueError(f"{field} must be a UTF-8 string") from exc
    return digest.hexdigest(), size


def _reject_constant(_value):
    raise ValueError("nonstandard numeric constants are invalid")


def _integer_array(text):
    try:
        values = json.loads(text, parse_constant=_reject_constant)
    except (ValueError, RecursionError) as exc:
        raise ValueError("expected a bounded integer array") from exc
    if type(values) is not list or len(values) > MAX_ITEMS:
        raise ValueError("expected a bounded integer array")
    if any(type(value) is not int or not MIN_INTEGER <= value <= MAX_INTEGER for value in values):
        raise ValueError("expected signed 64-bit integers")
    return values


def verify_integer_sort(*, subject_id: str, candidate: str, input_json: str) -> VerificationResult:
    """Require nondecreasing order and exact preservation of the input multiset.

    Task/subject errors raise ValueError. A malformed, out-of-domain or oversized
    textual candidate returns a bound rejection. Non-string/unencodable values
    raise ValueError because no original UTF-8 identity exists for them.
    """
    if not isinstance(subject_id, str) or not subject_id.strip():
        raise ValueError("subject_id must be a non-empty UTF-8 string")
    _identity(subject_id, "subject_id")
    if not isinstance(input_json, str) or len(input_json) > MAX_TEXT_BYTES:
        raise ValueError("input_json must be a UTF-8 string of at most 8192 bytes")
    reference_hash, input_size = _identity(input_json, "input_json")
    if input_size > MAX_TEXT_BYTES:
        raise ValueError("input_json must contain at most 8192 UTF-8 bytes")
    source = _integer_array(input_json)
    candidate_hash, candidate_size = _identity(candidate, "candidate")
    accepted = False
    reason = INVALID_CANDIDATE_REASON
    if candidate_size <= MAX_TEXT_BYTES:
        try:
            output = _integer_array(candidate)
        except ValueError:
            pass
        else:
            if any(left > right for left, right in zip(output, output[1:])):
                reason = "candidate is not in nondecreasing order"
            elif Counter(output) != Counter(source):
                reason = "candidate does not preserve the input multiset"
            else:
                accepted = True
                reason = "sorted output preserves the input multiset"
    return VerificationResult(subject_id=subject_id, candidate_sha256=candidate_hash,
                              reference_sha256=reference_hash, accepted=accepted,
                              verifier=VERIFIER, reason=reason)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", type=Path)
    args = parser.parse_args(argv)
    try:
        request = json.loads(args.request.read_text(encoding="utf-8"), parse_constant=_reject_constant)
        if type(request) is not dict:
            raise ValueError("request must be an object")
        result = verify_integer_sort(subject_id=request["subject_id"], candidate=request["candidate"],
                                     input_json=request["input_json"])
        print(json.dumps(asdict(result), sort_keys=True, allow_nan=False))
        return 0 if result.accepted else 1
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
