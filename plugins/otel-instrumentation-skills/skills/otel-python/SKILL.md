---
name: otel-python
description: "Add or debug OpenTelemetry in Python services, including FastAPI-style frameworks, async context, auto/manual instrumentation, structured logs and exporters."
license: Apache-2.0
---

# otel-python

Read [source policy](../../shared/source-policy.md), [observability policy](../../shared/observability-policy.md), [project discovery](../../shared/project-discovery.md) and [verification policy](../../shared/verification-policy.md) before acting. These paths resolve from this SKILL.md inside the installed plugin; do not resolve them from the user's working directory. Read them once per task and reuse them across specialist skills.

Inspect lockfiles, installed environment, interpreter, framework startup and worker model. Retrieve both the paired contrib/instrumentation version for the installed SDK line and the current PyPI SDK/exporter release line in batched lookups so installed pins and latest compatible candidates stay distinct without exceeding lookup or response-length budgets (keep bounded advisory plans concise and under 600 words). The distro, instrumentation and SDK need not share a version; look up current zero-code tooling, logging integration, exporters and declarative support rather than assuming entrypoints.

1. Locate automatic instrumentation and provider ownership. Choose framework integration versus manual boundaries from current support, not a frozen package list. Official GenAI instrumentations have their own repository, and similarly named packages on PyPI belong to other projects, so check the publisher.
2. Verify initialization timing in the actual worker/process lifecycle. Avoid double patching a framework or installing duplicate logging handlers. Logs import paths and the standard-library logging bridge have moved between packages across releases: resolve both from the installed versions. Check reload and multi-worker behavior.
3. Trace context through async tasks, `contextvars`, thread pools and messaging. Every FastAPI or async instrumentation plan must include an explicit test design for async task/`contextvars` propagation and overlapping concurrent requests so context leaks cannot hide behind a single happy path.
4. Retrieve exact APIs for metrics, readers/processors and log correlation. Keep metric attributes bounded; preserve useful request/user context in structured fields.
5. Inspect blocking export work, batching and exporter retry behavior from selected source. Measure overhead under representative concurrency; every FastAPI or ASGI plan must include an explicit ASGI lifespan/worker shutdown and flush test verifying buffered telemetry exports cleanly on process exit.
6. Validate imports/dependency compatibility, framework startup and emitted traces, metrics and correlated logs using an isolated sink.

Sources: https://github.com/open-telemetry/opentelemetry-python , https://github.com/open-telemetry/opentelemetry-python-contrib , https://github.com/open-telemetry/opentelemetry-python-genai and https://pypi.org .
