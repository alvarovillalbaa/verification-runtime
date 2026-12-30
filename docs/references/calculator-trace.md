# Correct final answers and valid transitions

Last updated: 2026-11-17

For initial x=0 and operations add 1; add 1, the correct trace is [0,1,2].
The stated trace [0,0,2] has the same correct answer, but both transitions are
invalid. A trace [0,2,3] has a wrong first transition and a locally valid second
transition; that local validity does not repair the earlier error.

The [calculator contract](../specs/calculator-trace-v1.md) therefore reports
initial_matches, local valid flags, process_valid and outcome_correct separately.
Redundant valid operations such as add zero or multiply by one remain valid.
The checker certifies arithmetic consistency, not minimality or useful reasoning.

For a complete valid path, start from the true initial value and require each
stated next value to equal the registered arithmetic operation on its stated
incoming value. Induction then binds every state to correct source execution.
Final correctness alone supplies none of those intermediate implications.

The complete canonical request digest binds request ID, initial, program and
all stated states. Separate task/state/configuration hashes aid diagnosis.
CLI evidence additionally binds original raw input bytes; formatting changes
can preserve canonical meaning while changing raw identity. These unsigned
identities do not authenticate execution, impose freshness or prevent replay.
The exact_match/v2 consumer is a separate contract and is not migrated here.

Lab's authored learning result (local Lab record `docs/results/2026/11-17/process-supervision-study.md`)
compares actual outcome/process/mixed policy updates with frozen data and
held-out compositions/lengths. The learner's reward mapping and interpretation
belong to Lab. This checker performs only bounded registered integer operations,
without candidate code execution or a general symbolic-math engine.
