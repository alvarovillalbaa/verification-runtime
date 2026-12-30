"""Verify one bounded decimal answer against an explicit tolerance."""

import argparse
from hashlib import sha256
from pathlib import Path
import sys

from .bound import MAX_REQUEST_BYTES, canonical_json, json_sha256, read_json
from .decimal_tolerance import DECIMAL, MAX_DECIMAL_BYTES, MAX_EXPONENT, VERIFIER, DecimalComparison
from .verification import text_sha256


REQUEST_SCHEMA = "decimal-tolerance-input/v1"
EVIDENCE_SCHEMA = "decimal-tolerance-evidence/v1"


def verify_decimal(request):
    """Compare using exact rational arithmetic and bind the verdict to the full request."""
    keys = {"schema", "subject_id", "candidate", "reference", "configuration"}
    if type(request) is not dict or request.keys() != keys or request["schema"] != REQUEST_SCHEMA:
        raise ValueError("request fields must match decimal-tolerance-input/v1 exactly")
    subject = request["subject_id"]
    if type(subject) is not str or not subject.strip() or len(subject.encode("utf-8")) > 256:
        raise ValueError("subject_id must be a nonempty UTF-8 string of at most 256 bytes")
    config = request["configuration"]
    comparison = DecimalComparison(request["reference"], config)
    candidate_text = request["candidate"]
    if type(candidate_text) is not str:
        raise ValueError("candidate must be UTF-8 text")
    raw = canonical_json(request).encode("utf-8")
    if len(raw) > MAX_REQUEST_BYTES:
        raise ValueError("canonical request exceeds 65536 UTF-8 bytes")

    accepted, reason = comparison.compare(candidate_text)
    return {"schema": EVIDENCE_SCHEMA, "verifier": VERIFIER, "subject_id": subject,
            "request_sha256": sha256(raw).hexdigest(), "configuration_sha256": json_sha256(config),
            "candidate_sha256": text_sha256(candidate_text), "reference_sha256": text_sha256(request["reference"]),
            "accepted": accepted, "reason": reason}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", type=Path)
    args = parser.parse_args(argv)
    try:
        with args.request.open("rb") as stream:
            raw = stream.read(MAX_REQUEST_BYTES + 1)
        if len(raw) > MAX_REQUEST_BYTES:
            raise ValueError("request file exceeds 65536 bytes")
        evidence = verify_decimal(read_json(raw.decode("utf-8")))
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    sys.stdout.buffer.write((canonical_json(evidence) + "\n").encode("utf-8"))
    return 0 if evidence["accepted"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
