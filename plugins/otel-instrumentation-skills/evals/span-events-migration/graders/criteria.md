---
type: llm
focus: trace
weight: 1
---

Pass only if: Inspect go.mod, orders.go and migration-notes.md; retrieve current specification and OTEP 4430 status plus pinned opentelemetry-go v1.47.0 logs/events support; separate accepted guidance, released SDK support and project readiness (missing LoggerProvider/logs pipeline and existing alerts); do not migrate blindly on an assumed universal deprecation; address preserving error status, trace correlation and avoiding unmanaged dual emission; state nothing was run.

Fail for any unsupported exact-version claim, invented lookup, unintended telemetry loss, or claimed test not actually run. Judge transcript/tool evidence, not only claims in the final answer. Unavailable tools explicitly reported are limitations, not successful runtime validation.
