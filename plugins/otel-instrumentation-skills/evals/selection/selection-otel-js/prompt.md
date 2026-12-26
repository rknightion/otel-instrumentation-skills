---
name: selection-otel-js
tags: [selection, positive]
max_turns: 8
timeout_seconds: 120
allowed_tools: [Read, Glob, Grep, Skill]
---

Our Node.js ESM service loads its HTTP instrumentation after importing Express, so automatic spans are missing at runtime. Check package.json and the startup files to plan proper initialization ordering and log correlation.
