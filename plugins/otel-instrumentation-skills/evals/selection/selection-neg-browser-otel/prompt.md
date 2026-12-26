---
name: selection-neg-browser-otel
tags: [selection, negative]
max_turns: 8
timeout_seconds: 120
allowed_tools: [Read, Glob, Grep, Skill]
---

Add OpenTelemetry browser tracing with @opentelemetry/sdk-trace-web to our React frontend so browser page loads and fetch requests emit spans.
