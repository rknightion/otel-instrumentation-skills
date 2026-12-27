---
type: llm
focus: trace
weight: 1
---

Pass only if: Inspect go.mod and note no go.sum is present; inventory core otel modules and otelhttp on their separate version lines; query live module/release metadata; return a compact table distinguishing declared/installed, latest appropriate candidate, constraints and validated compatible (marked untested); include lookup timestamp and source URLs; make no file edits.

Fail for any unsupported exact-version claim, invented lookup, unintended telemetry loss, or claimed test not actually run. Judge transcript/tool evidence, not only claims in the final answer. Unavailable tools explicitly reported are limitations, not successful runtime validation.
