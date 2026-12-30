"""Independent authored trace verification; no trainer or Lab dependency."""

import json
from verification_runtime.calculator import verify_trace

request = {"schema": "calculator-trace-input/v1", "request_id": "example", "initial": 0,
           "program": [{"operation": "add", "operand": 1}, {"operation": "add", "operand": 1}],
           "states": [0, 0, 2]}
rejected = verify_trace(request)
assert rejected["outcome_correct"] and not rejected["process_valid"] and not rejected["accepted"]
request["states"] = [0, 1, 2]
accepted = verify_trace(request)
assert accepted["accepted"]
print(json.dumps({"checker": accepted["checker"], "correct_trace_accepted": True,
                  "cancelling_errors_rejected": True, "request_identity_changed":
                  accepted["request_sha256"] != rejected["request_sha256"]}, sort_keys=True))
