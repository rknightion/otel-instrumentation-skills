---
name: selection-otel-upgrade
tags: [selection, positive]
max_turns: 8
timeout_seconds: 120
allowed_tools: [Read, Glob, Grep, Skill]
---

We need to upgrade the pinned OpenTelemetry Go dependencies in go.mod to the latest compatible releases. Analyze breaking changelog entries, plan the smallest coordinated bump, and explain how to compare emitted telemetry before and after.
