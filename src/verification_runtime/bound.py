"""Unsigned versioned verification requests and evidence over complete JSON inputs.

This producer executes a registered exact-match or decimal checker. It does not
authenticate the caller, choose consumer policy, or prevent cross-call replay.
"""

import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import sys
import time

from .decimal_tolerance import VERIFIER as DECIMAL_CHECKER, DecimalComparison


REQUEST_SCHEMA = "verification-request/v1"
EVIDENCE_SCHEMA = "verification-evidence/v1"
CHECKER = "exact_match/v2"
MAX_REQUEST_BYTES = 65536
MAX_REQUEST_ID_BYTES = 256
MAX_JSON_DEPTH = 64
REQUEST_KEYS = frozenset({
    "schema", "request_id", "issued_at", "expires_at", "task", "candidate",
    "reference", "checker", "configuration",
})
EVIDENCE_KEYS = frozenset({
    "schema", "request_id", "request_sha256", "task_sha256", "candidate_sha256",
    "reference_sha256", "checker", "configuration_sha256", "completed_at",
    "accepted", "reason",
})


def _utf8(text):
    if type(text) is not str:
        raise ValueError("JSON text must be a native string")
    try:
        return text.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ValueError("JSON strings must be valid UTF-8") from exc


def _validate_native(value, active, depth=0):
    if depth > MAX_JSON_DEPTH:
        raise ValueError("JSON nesting exceeds depth 64")
    kind = type(value)
    if kind is str:
        _utf8(value)
    elif value is None or kind in (bool, int):
        return
    elif kind is float:
        if not math.isfinite(value):
            raise ValueError("JSON numbers must be finite")
    elif kind in (list, dict):
        identity = id(value)
        if identity in active:
            raise ValueError("JSON containers must not contain cycles")
        active.add(identity)
        try:
            if kind is dict:
                for key, item in value.items():
                    if type(key) is not str:
                        raise ValueError("JSON object keys must be native strings")
                    _utf8(key)
                    _validate_native(item, active, depth + 1)
            else:
                for item in value:
                    _validate_native(item, active, depth + 1)
        finally:
            active.remove(identity)
    else:
        raise ValueError("only native JSON value types are accepted")


def canonical_json(value) -> str:
    """Canonical Python JSON encoding after strict native-type/UTF-8 validation."""
    try:
        _validate_native(value, set())
        return json.dumps(value, sort_keys=True, separators=(",", ":"),
                          ensure_ascii=False, allow_nan=False)
    except RecursionError as exc:
        raise ValueError("JSON nesting exceeds the supported parser/encoder depth") from exc
    except (OverflowError, TypeError) as exc:
        raise ValueError("JSON value cannot be represented canonically") from exc


def json_sha256(value) -> str:
    """Hash the complete canonical JSON bytes, without semantic field selection."""
    return sha256(_utf8(canonical_json(value))).hexdigest()


def _unique_object(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError("duplicate JSON object key")
        value[key] = item
    return value


def _reject_constant(_constant):
    raise ValueError("nonfinite/nonstandard JSON numeric constants are invalid")


def _transport_float(token):
    value = float(token)
    if value == 0.0 and any(digit in "123456789" for digit in token.lower().partition("e")[0]):
        raise ValueError("JSON number underflows to zero")
    return value


def read_json(text: str):
    """Parse bounded UTF-8 transport JSON, rejecting duplicate keys at all depths."""
    if len(_utf8(text)) > MAX_REQUEST_BYTES:
        raise ValueError("JSON transport exceeds 65536 UTF-8 bytes")
    try:
        value = json.loads(text, object_pairs_hook=_unique_object, parse_constant=_reject_constant,
                           parse_float=_transport_float)
        _validate_native(value, set())
        return value
    except RecursionError as exc:
        raise ValueError("JSON nesting exceeds the supported parser/encoder depth") from exc


def _validated_request(request):
    if type(request) is not dict:
        raise ValueError("request must be a native JSON object")
    encoded = canonical_json(request)
    if len(_utf8(encoded)) > MAX_REQUEST_BYTES:
        raise ValueError("canonical request exceeds 65536 UTF-8 bytes")
    result = read_json(encoded)
    if set(result) != REQUEST_KEYS:
        raise ValueError("request fields must match verification-request/v1 exactly")
    if result["schema"] != REQUEST_SCHEMA:
        raise ValueError("unsupported request schema")
    request_id = result["request_id"]
    if type(request_id) is not str or not request_id.strip() or len(_utf8(request_id)) > MAX_REQUEST_ID_BYTES:
        raise ValueError("request_id must be a nonempty UTF-8 string of at most 256 bytes")
    issued, expires = result["issued_at"], result["expires_at"]
    if type(issued) is not int or issued < 0 or type(expires) is not int or expires <= issued:
        raise ValueError("request timestamps require integer 0 <= issued_at < expires_at")
    if type(result["task"]) is not dict or not result["task"]:
        raise ValueError("task must be a nonempty JSON object")
    if type(result["candidate"]) is not str or (result["reference"] is not None and type(result["reference"]) is not str):
        raise ValueError("candidate and any reference must be native UTF-8 strings")
    checker = result["checker"]
    config = result["configuration"]
    if checker == DECIMAL_CHECKER:
        return result, DecimalComparison(result["reference"], config)
    if checker != CHECKER:
        raise ValueError("checker is not registered")
    if type(config) is not dict or set(config) != {"normalization"} or config["normalization"] not in ("strip", "identity"):
        raise ValueError("exact_match/v2 configuration requires only normalization=strip or identity")
    return result, None


def validate_request(request) -> dict:
    """Validate the complete wire schema and return a detached plain-JSON copy."""
    result, _ = _validated_request(request)
    return result


def _execute_exact_match(candidate, reference, normalization):
    if reference is None:
        return False, "task has no expected answer"
    accepted = (candidate.strip() == reference.strip()) if normalization == "strip" else candidate == reference
    return accepted, "matched expected answer" if accepted else "did not match expected answer"


def _completion_clock(request, completed):
    if type(completed) is not int or not request["issued_at"] <= completed <= request["expires_at"]:
        raise ValueError("completion time must be an integer within the request validity interval")
    return completed


def verify_request(request, *, completed_at=None) -> dict:
    """Execute a fully bound request during its declared validity interval.

    completed_at defaults to current integer wall-clock seconds. A supplied
    timestamp is an explicit caller assertion, not trusted-time attestation.
    Consumer acceptance must separately check its own policy and trusted clock.
    """
    request, decimal = _validated_request(request)
    completed = _completion_clock(request, int(time.time()) if completed_at is None else completed_at)
    # Clock rejection precedes answer execution. No dynamic checker/code loading.
    if decimal is None:
        accepted, reason = _execute_exact_match(request["candidate"], request["reference"],
                                               request["configuration"]["normalization"])
    else:
        accepted, reason = decimal.compare(request["candidate"])
    if completed_at is None:
        completed = _completion_clock(request, int(time.time()))
    evidence = {
        "schema": EVIDENCE_SCHEMA,
        "request_id": request["request_id"],
        "request_sha256": json_sha256(request),
        "task_sha256": json_sha256(request["task"]),
        "candidate_sha256": sha256(_utf8(request["candidate"])).hexdigest(),
        "reference_sha256": sha256(_utf8(request["reference"])).hexdigest() if request["reference"] is not None else None,
        "checker": request["checker"],
        "configuration_sha256": json_sha256(request["configuration"]),
        "completed_at": completed,
        "accepted": accepted,
        "reason": reason,
    }
    return evidence


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--completed-at", type=int)
    args = parser.parse_args(argv)
    try:
        with args.input.open("rb") as handle:
            raw = handle.read(MAX_REQUEST_BYTES + 1)
        if len(raw) > MAX_REQUEST_BYTES:
            raise ValueError("input file exceeds 65536 bytes")
        request = read_json(raw.decode("utf-8"))
        evidence = verify_request(request, completed_at=args.completed_at)
        with args.output.open("x", encoding="utf-8") as handle:
            handle.write(canonical_json(evidence) + "\n")
        return 0 if evidence["accepted"] else 1
    except (OSError, ValueError, TypeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
