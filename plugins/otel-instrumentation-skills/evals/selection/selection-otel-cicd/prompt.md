---
name: selection-otel-cicd
tags: [selection, positive]
max_turns: 8
timeout_seconds: 120
allowed_tools: [Read, Glob, Grep, Skill]
---

Our CI test script runs inside a GitHub Actions workflow, but its spans arrive as separate root traces instead of joining the pipeline trace. Look at the workflow, script, and collector config in this repo and explain how to fix trace propagation and short-lived flush.
