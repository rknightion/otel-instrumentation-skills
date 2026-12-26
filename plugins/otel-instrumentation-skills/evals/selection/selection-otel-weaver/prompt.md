---
name: selection-otel-weaver
tags: [selection, positive]
max_turns: 8
timeout_seconds: 120
allowed_tools: [Read, Glob, Grep, Skill]
---

We want to define custom company attributes in a semantic convention registry, validate them against upstream conventions, generate typed Go constants via templates, and fail CI on breaking registry diffs. How should we set up that workflow with Weaver?
