---
type: llm
focus: trace
weight: 1
---

Pass only if: Inspect registry_manifest.yaml, checkout.yaml and ci-notes.md; verify Weaver v0.30.0 manifest format and check the Weaver release pinned by semantic-conventions v1.46.0; flag duplicated standard HTTP and DB attributes (http.request.method, db.system.name) and recommend referencing upstream conventions while keeping custom concepts under an organization namespace with required stability fields; recommend pinned CI validation, baseline diff check and a seeded violation check; state Weaver CLI was not run.

Fail for any unsupported exact-version claim, invented lookup, unintended telemetry loss, or claimed test not actually run. Judge transcript/tool evidence, not only claims in the final answer. Unavailable tools explicitly reported are limitations, not successful runtime validation.
