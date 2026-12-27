---
type: llm
focus: trace
weight: 1
---

Pass only if: Inspect go.mod, otel-config.yaml and deploy-notes.md; verify file_format and accepted schema subset against pinned otelconf v0.27.0 parser source and opentelemetry-configuration schema; flag that env vars like OTEL_RESOURCE_ATTRIBUTES and OTEL_PROPAGATORS are ignored unless mapped in the YAML; flag the unrequested 0.1 ratio sampler and preserve telemetry; keep secret env reference unresolved; distinguish schema, parser and runtime export validation and state none ran.

Fail for any unsupported exact-version claim, invented lookup, unintended telemetry loss, or claimed test not actually run. Judge transcript/tool evidence, not only claims in the final answer. Unavailable tools explicitly reported are limitations, not successful runtime validation.
