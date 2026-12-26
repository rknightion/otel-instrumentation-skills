---
name: selection-neg-non-otel
tags: [selection, negative]
max_turns: 8
timeout_seconds: 120
allowed_tools: [Read, Glob, Grep, Skill]
---

Write a Python function that parses a CSV of timestamps, deduplicates entries by ISO date, and sorts them in descending order.
