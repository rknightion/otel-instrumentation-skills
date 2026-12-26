---
name: selection-otel-collector-builder
tags: [selection, positive]
max_turns: 8
timeout_seconds: 120
allowed_tools: [Read, Glob, Grep, Skill]
---

We want to assemble a custom OpenTelemetry Collector binary using OCB that bundles a local custom processor alongside standard contrib receivers. How should we structure the builder manifest, align core and contrib module versions, and make the container build reproducible in CI?
