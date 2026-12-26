---
name: selection-otel-telemetrygen
tags: [selection, positive]
max_turns: 8
timeout_seconds: 120
allowed_tools: [Read, Glob, Grep, Skill]
---

We need to send a small, bounded batch of synthetic traces and metrics to our local OpenTelemetry Collector to verify the pipeline transforms and sink counts. How should we generate that test traffic with the Collector's test traffic generator?
