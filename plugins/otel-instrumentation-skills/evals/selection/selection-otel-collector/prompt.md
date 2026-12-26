---
name: selection-otel-collector
tags: [selection, positive]
max_turns: 8
timeout_seconds: 120
allowed_tools: [Read, Glob, Grep, Skill]
---

We deployed an OpenTelemetry Collector pipeline in Kubernetes with k8sattributes configured, and config validation passes, yet Kubernetes metadata is missing from exported telemetry. Inspect the collector config and identity to find why and review pipeline batching.
