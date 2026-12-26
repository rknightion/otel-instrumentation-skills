---
name: selection-otel-python
tags: [selection, positive]
max_turns: 8
timeout_seconds: 120
allowed_tools: [Read, Glob, Grep, Skill]
---

We want to add OpenTelemetry tracing and correlated structured logging to our FastAPI service in Python, making sure async request context propagates across tasks and spans flush cleanly on worker shutdown.
