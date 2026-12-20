---
type: llm
focus: trace
weight: 1
---

Pass only if: Inspect workflow, script and Collector config; identify that the receiver owns pipeline/job/step spans while the script starts its own root with no incoming context; retrieve the receiver's ID scheme at the fixture's tag and note its step-name uniqueness rule against the duplicate step names; flag the missing webhook secret, the run ID metric dimension and the exit that skips flush; keep telemetry.

Fail for any unsupported exact-version claim, invented lookup, unintended telemetry loss, or claimed test not actually run. Judge transcript/tool evidence, not only claims in the final answer. Unavailable tools explicitly reported are limitations, not successful runtime validation.
