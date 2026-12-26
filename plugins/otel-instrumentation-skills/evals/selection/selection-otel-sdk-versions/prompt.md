---
name: selection-otel-sdk-versions
tags: [selection, positive]
max_turns: 8
timeout_seconds: 120
allowed_tools: [Read, Glob, Grep, Skill]
---

Before we touch any code, inventory the OpenTelemetry modules in go.mod and find the current released version lines and compatibility constraints for each package, separating what is installed from the latest upstream releases.
