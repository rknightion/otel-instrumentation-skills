---
name: selection-otel-span-events-to-logs-migration
tags: [selection, positive]
max_turns: 8
timeout_seconds: 120
allowed_tools: [Read, Glob, Grep, Skill]
---

Our services call span.RecordError and AddEvent for application exceptions and domain events. Should we migrate those span events to structured OpenTelemetry log records now, and how do we check whether the current specification and our SDK version support that migration?
