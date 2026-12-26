---
name: selection-otel-ottl
tags: [selection, positive]
max_turns: 8
timeout_seconds: 120
allowed_tools: [Read, Glob, Grep, Skill]
---

In our Collector transform processor, we want to rewrite span names like /orders/98421 to a parameterized route pattern while keeping the original path in an attribute when present. Inspect the collector version and config and write safe transform statements.
