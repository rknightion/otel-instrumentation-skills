---
name: selection-otel-instrumentation
tags: [selection, positive]
max_turns: 8
timeout_seconds: 120
allowed_tools: [Read, Glob, Grep, Skill]
---

Our logs and metrics include unbounded user IDs and high-cardinality attributes, and we are considering dropping spans to cut backend costs. Review the telemetry signal quality and mapping here so we fix cardinality and overhead without losing useful signals.
