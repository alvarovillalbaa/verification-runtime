# Bounded calculator trace v1

Last updated: 2026-11-17

Status: additive local candidate. Existing exact-match, sorting, bound transport,
root imports and package metadata are unchanged. This contract is separate from
exact_match/v2 evidence and is not silently accepted by its dataset consumer.

Import `execute_program` and `verify_trace` from
`verification_runtime.calculator`. A request has exactly schema
`calculator-trace-input/v1`, a nonempty UTF-8 request_id of at most 256 bytes,
an integer initial value, a program array and a states array containing the
initial and one stated value after each instruction. Each instruction has only
operation and operand. Registered operations are add, sub, mul and exact div.

Programs contain 1..32 instructions; operands are integers in [-1000,1000].
Initial, reference and stated values are integers in [-1000000,1000000].
Booleans, floats, unknown fields/operations, division by zero, nonintegral
source division and out-of-bound source execution reject. There is no eval,
candidate-code execution, artifact fetching, service or dependency.

The checker returns detached calculator-trace-evidence/v1 with checker
calculator_trace/v1, complete canonical request identity, separate task and
stated-state identities, checker configuration/identity, reference execution,
initial_matches, local step verdicts, process_valid, outcome_correct and
accepted. A step compares its stated output with arithmetic applied to its
stated incoming value. Invalid division/bounds in a candidate step produce a
false step verdict with an explicit reason. Process validity additionally
requires the correct initial value. Acceptance requires process and outcome.

Canonical semantic hashes use the existing strict bound module's canonical
UTF-8 JSON without a trailing newline. Evidence is unsigned, with no freshness,
authentication or replay-registry claim. Trainers/consumers own any reward,
clock, teacher eligibility and policy; the checker returns no reward value.

## CLI and examples

```sh
PYTHONPATH=src python3.11 -B -m verification_runtime.calculator --input examples/calculator-trace.json
PYTHONPATH=src python3.11 -B examples/calculator_trace.py
```

The first authored example has the right final answer through two wrong steps,
so it returns exit 1 with evidence. Exit 0 means a valid complete trace; 2 means
invalid input/I/O. The JSON-only transport rejects duplicate fields, nonfinite
numbers and malformed UTF-8. Raw input and evidence are bounded at 65536 bytes.
Optional --sha256 binds the original input bytes; CLI output additionally
retains raw_input_sha256. --output must name a new file. Publication writes and
fsyncs a temporary sibling, then exclusively links it and removes the temporary
on success/failure. Existing outputs remain unchanged.

The [independent example](../../examples/calculator_trace.py) contrasts accepted
steps and cancelling errors. Lab's pre-main protocol (local Lab record `experiments/process_supervision/PROTOCOL-v1.md`)
owns the separate finite-policy learning comparison. Prior installed receipts
retain their earlier five-module snapshot; new package/scientific acceptance
must identify this complete candidate. This is not general symbolic math,
a sandbox, language-model reasoning or an existing dataset-consumer migration.

The later A20 acceptance (local Lab record `docs/results/2026/11-17/process-supervision-study.md`)
records 67 installed tests, the complete learning/source repeat/installed
comparison, native model/byte readback and owned teardown. The first package
harness failure and corrected v2 tool are preserved independently of this
unchanged checker candidate.
