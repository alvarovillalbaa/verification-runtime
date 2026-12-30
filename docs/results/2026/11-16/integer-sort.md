# Integer-sort adapter source verification

Last updated: 2026-11-16

The additive integer_sort/v1 adapter accepts only correctly ordered permutations
of bounded integer-array inputs. It preserves the existing VerificationResult
type and the original exact-match source, metadata and test bytes.

## Executed checks

From the verification-runtime checkout:

```sh
PYTHONPATH=src python3 -B -m unittest discover -s tests/unit -v
PYTHONPATH=src python3 -B -m unittest discover -s tests/adversarial -v
PYTHONPATH=src python3 -B -m unittest discover -s tests -p 'test_verification.py' -v
PYTHONPATH=src python3 -B -m verification_runtime.sorting examples/integer-sort.json
git diff --check
```

Observed: nine sorting unit tests, five sorting adversarial tests and three
unchanged exact-match regression tests passed. The standalone module CLI
accepted the duplicate/negative-value example; unit checks exercised its
accepted/rejected/invalid exit codes.

Behavior checks cover sorting order, exact multiplicities, empty/nonempty
inputs, signed 64-bit endpoints, the 128-item limit, the exact 8192-byte text
boundary, raw hash binding and immutable results. Candidate rejection checks
include floats, booleans, nonstandard constants, wrong shapes, malformed JSON,
deep nesting, very long integer literals, oversized output and code-like text.
The latter remains ordinary rejected text and is never executed.

## Preserved boundary and proof limits

Existing `src/verification_runtime` Python files, pyproject metadata and
`tests/test_verification.py` were preserved byte-identically. The new direct
submodule does not change exact_match/v1 imports or CLI dispatch. Package version
metadata remains unchanged; the sorting adapter has its own verifier identity.
Consumers of the extended source select a new complete package file-set lock.

The result hashes bind raw candidate and input-array JSON text, without signed
execution attestation or complete task/configuration binding. Correct reward
mapping and independent evaluation remain consumer responsibilities. Lab owns
the separate finite reward-hacking comparison and trusted sorting oracle.

Only source execution was checked at this stage. No wheel build, fresh install,
dependency download, provider, GPU, network or code sandbox operation occurred.
The initial Storage Guard failure deferred build/fresh-install acceptance.
Later acceptance under an explicit task exception verified the locked local
wheel and fresh isolated native/CLI execution. [Lab's report](../../../../../lab/docs/results/2026/11-16/rl-installed-acceptance.md)
and [receipt](../../../../../lab/docs/results/2026/11-16/rl-installed-acceptance-v1.json)
own that separate proof, including 43 installed runtime tests. It does not
establish publication, pin changes or normal Git-URL dependency resolution.
This is a bounded integer sorting verifier, not general algorithm correctness,
code execution, JSON Schema or a scientific-release claim.
