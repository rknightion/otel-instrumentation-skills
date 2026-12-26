---
name: selection-otel-go
tags: [selection, positive]
max_turns: 8
timeout_seconds: 120
allowed_tools: [Read, Glob, Grep, Skill]
---

Requests hitting our Go HTTP service lose the incoming traceparent and produce duplicate server spans. Inspect go.mod and main.go to diagnose the context propagation, provider setup, and span creation.
