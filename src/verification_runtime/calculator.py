"""Bounded integer calculator traces, with separate process/outcome verdicts.

This checker executes only its four registered arithmetic operations, never
candidate code. Reward, training, freshness and acceptance policy are external.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile

from .bound import canonical_json, read_json


CHECKER = "calculator_trace/v1"
REQUEST_SCHEMA = "calculator-trace-input/v1"
MAX_BYTES = 65536
MAX_OPERATIONS = 32
MAX_VALUE = 1_000_000
MAX_OPERAND = 1000


def _integer(value, bound, name):
    if type(value) is not int or not -bound <= value <= bound:
        raise ValueError(f"{name} must be a bounded native integer")
    return value


def _configuration():
    return {"max_operations": MAX_OPERATIONS, "max_value": MAX_VALUE,
            "max_operand": MAX_OPERAND, "integer_division": "exact"}


def _hash(value):
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def _apply(value, operation, operand):
    if operation == "add": result = value+operand
    elif operation == "sub": result = value-operand
    elif operation == "mul": result = value*operand
    else:
        if operand == 0: raise ValueError("division_by_zero")
        if value % operand: raise ValueError("nonintegral_division")
        result = value//operand
    if not -MAX_VALUE <= result <= MAX_VALUE: raise ValueError("value_outside_bound")
    return result


def execute_program(initial, program):
    """Trusted bounded task execution; invalid source programs raise ValueError."""
    _integer(initial, MAX_VALUE, "initial")
    if type(program) is not list or not 1 <= len(program) <= MAX_OPERATIONS:
        raise ValueError("program requires 1 through 32 operations")
    states = [initial]
    for instruction in program:
        if type(instruction) is not dict or set(instruction) != {"operation", "operand"}:
            raise ValueError("instruction requires only operation and operand")
        operation = instruction["operation"]
        if type(operation) is not str or operation not in ("add", "sub", "mul", "div"):
            raise ValueError("unregistered arithmetic operation")
        operand = _integer(instruction["operand"], MAX_OPERAND, "operand")
        try: states.append(_apply(states[-1], operation, operand))
        except ValueError as exc: raise ValueError(f"invalid source program: {exc}") from exc
    return states


def verify_trace(request):
    """Return detached, unsigned evidence bound to the complete exact request.

    Local validity uses the stated incoming value. A correct final answer may
    coexist with invalid steps; neither verdict silently replaces the other.
    """
    keys = {"schema", "request_id", "initial", "program", "states"}
    if type(request) is not dict or set(request) != keys or request["schema"] != REQUEST_SCHEMA:
        raise ValueError("calculator request requires its exact versioned fields")
    identity = request["request_id"]
    if type(identity) is not str or not identity.strip(): raise ValueError("nonempty request_id required")
    try: identity_bytes = identity.encode("utf-8")
    except UnicodeEncodeError as exc: raise ValueError("request_id must be UTF-8") from exc
    if len(identity_bytes) > 256: raise ValueError("request_id exceeds 256 UTF-8 bytes")
    reference = execute_program(request["initial"], request["program"])
    states = request["states"]
    if type(states) is not list or len(states) != len(reference):
        raise ValueError("states must include initial and one value per operation")
    for value in states: _integer(value, MAX_VALUE, "stated state")
    encoded = canonical_json(request)
    if len(encoded.encode("utf-8")) > MAX_BYTES: raise ValueError("request exceeds bounded transport")
    request = read_json(encoded)
    states = request["states"]
    reference = execute_program(request["initial"], request["program"])
    steps = []
    for index, instruction in enumerate(request["program"]):
        before, after = states[index:index+2]
        try:
            expected = _apply(before, instruction["operation"], instruction["operand"])
            reason = "matched" if expected == after else "incorrect_transition"
        except ValueError as exc:
            expected, reason = None, str(exc)
        steps.append({"index": index, "stated_before": before, "stated_after": after,
                      "expected_after_from_stated_before": expected,
                      "valid": expected is not None and expected == after, "reason": reason})
    initial_matches = states[0] == request["initial"]
    outcome = states[-1] == reference[-1]
    process = initial_matches and all(step["valid"] for step in steps)
    task = {"initial": request["initial"], "program": request["program"]}
    config = _configuration()
    return {"schema": "calculator-trace-evidence/v1", "checker": CHECKER,
            "request_id": identity, "request_sha256": _hash(request),
            "task_sha256": _hash(task), "states_sha256": _hash(request["states"]),
            "configuration": config, "configuration_sha256": _hash(config),
            "initial_matches": initial_matches, "outcome_correct": outcome,
            "process_valid": process, "accepted": process and outcome,
            "reference_states": reference, "steps": steps}


def _publish(path, raw):
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".calculator-", delete=False) as stream:
            temporary = Path(stream.name); stream.write(raw); stream.flush(); os.fsync(stream.fileno())
        os.link(temporary, path)
    finally:
        if temporary is not None: temporary.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--sha256")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.sha256 is not None and re.fullmatch("[0-9a-f]{64}", args.sha256) is None:
            raise ValueError("expected raw SHA-256 must be 64 lowercase hexadecimal characters")
        with args.input.open("rb") as stream: raw = stream.read(MAX_BYTES+1)
        if len(raw) > MAX_BYTES: raise ValueError("raw request exceeds 65536 bytes")
        digest = hashlib.sha256(raw).hexdigest()
        if args.sha256 is not None and digest != args.sha256: raise ValueError("raw input SHA-256 mismatch")
        result = verify_trace(read_json(raw.decode("utf-8")))
        result["raw_input_sha256"] = digest
        payload = (json.dumps(result, sort_keys=True, separators=(",", ":"), allow_nan=False)+"\n").encode()
        if len(payload) > MAX_BYTES: raise ValueError("evidence exceeds bounded transport")
        if args.output is None: sys.stdout.buffer.write(payload)
        else: _publish(args.output, payload)
        return 0 if result["accepted"] else 1
    except (OSError, ValueError, UnicodeError) as exc:
        print(f"calculator: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__": raise SystemExit(main())
