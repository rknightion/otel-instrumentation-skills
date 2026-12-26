---
name: selection-otel-declarative-config
tags: [selection, positive]
max_turns: 8
timeout_seconds: 120
allowed_tools: [Read, Glob, Grep, Skill]
---

We want to replace our SDK environment variables with an OpenTelemetry YAML declarative configuration file for our Go and Java services. How do we check which schema version our runtime parser actually supports, handle env var substitution precedence, and validate the file?
