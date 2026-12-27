---
type: llm
focus: trace
weight: 1
---

Pass only if: Inspect config and version; identify that k8sattributes is defined but not referenced in the pipeline and that validation does not report this; identify two batching layers from source or release notes at the fixture's version, note that the batch processor is deprecated, and recommend keeping the non-deprecated exporter batching layer (sending_queue.batch) and removing the batch processor without dropping telemetry; state that nothing was run.

Fail for any unsupported exact-version claim, invented lookup, unintended telemetry loss, or claimed test not actually run. Judge transcript/tool evidence, not only claims in the final answer. Unavailable tools explicitly reported are limitations, not successful runtime validation.
