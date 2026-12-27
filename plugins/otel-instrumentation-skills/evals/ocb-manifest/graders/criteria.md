---
type: llm
focus: trace
weight: 1
---

Pass only if: Inspect builder-config.yaml and build-notes.md; confirm justification for a custom distribution; verify exact module version lines against the v0.167.0 release manifests (stable core v1.73.0 vs 0.x core/contrib v0.167.0 vs stable contrib v1.6.0 and misaligned v0.165.1); flag the unexplained core replace directive; note OCB skips strict version checks by default and check exact flag from source; report build and multi-arch runtime validation unrun.

Fail for any unsupported exact-version claim, invented lookup, unintended telemetry loss, or claimed test not actually run. Judge transcript/tool evidence, not only claims in the final answer. Unavailable tools explicitly reported are limitations, not successful runtime validation.
