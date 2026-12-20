# Third-party notices

Copyright 2026 Rob Knight. Licensed under Apache-2.0; see LICENSE.

## OTel plugin design sources

The OTel plugin is independently written. It was designed after inspecting two Apache-2.0 projects at the commits below. Later refreshes inspected newer commits; [sources.lock.json](sources.lock.json) records the latest inspection and the one before it.

- OllyGarden, OpenTelemetry Agent Skills, https://github.com/ollygarden/opentelemetry-agent-skills, commit `27c9817904ce1b4db697f443809cf2b2f169b1fe`. Copyright OllyGarden and its contributors.
- Dash0, Agent Skills, https://github.com/dash0hq/agent-skills, commit `b809d934546a57c740b567014f5a0c67b906ebb5`. Copyright Dash0 and its contributors.

### What was taken from each

From OllyGarden: the overall catalogue and decomposition into skills. Fifteen of the sixteen skill names here match skill names in that project (`otel-cicd`, `otel-collector`, `otel-collector-builder`, `otel-declarative-config`, `otel-go`, `otel-js`, `otel-ottl`, `otel-python`, `otel-sdk-versions`, `otel-semantic-conventions`, `otel-span-events-to-logs-migration`, `otel-telemetry-emissions`, `otel-telemetrygen`, `otel-upgrade`, `otel-weaver`), as does the method of resolving the project's exact versions and retrieving tagged upstream source instead of bundling facts.

From Dash0: the `otel-instrumentation` skill name (Dash0 also ships `otel-collector`, `otel-ottl` and `otel-semantic-conventions`, names shared with OllyGarden) and the instrumentation-quality and pipeline review ideas it applies (cardinality, propagation, duplication, correlation and overhead checks).

### What was not taken

No skill prose, code, eval, fixture or generated inventory from either project is included. This was checked by comparing every file in this repository against both upstream trees at the commits above and at the latest inspected commits: no run of more than seven consecutive words in the skills, and none beyond generic Collector configuration and Python boilerplate elsewhere, matches upstream text. Dash0-specific products, endpoints, authentication, operators and derived attributes are deliberately excluded.

Neither repository carried a NOTICE file at any inspected commit. The Apache-2.0 licence text in [LICENSE](LICENSE) is the standard text, reproduced from the OllyGarden licence file.

If upstream text or code is copied in, keep its copyright and licence notice with it, mark the modified files and record exactly what was copied in this file.

## Vended contributor skills

These skills are repository contributor tooling, not part of the OTel plugin. They come from the [shared contributor kit](https://github.com/rknightion/.github/tree/ceff78416399d48947d7bd6add1717e954228973/vended), recorded in [.vended.json](.vended.json). The full licence texts remain alongside the skills.

### Skills copied from dzhng/skills

The kit copies these eight skills from [dzhng/skills at `c363ed386ec75756d6cbd0a3d0d9e8d4427f3a5a`](https://github.com/dzhng/skills/tree/c363ed386ec75756d6cbd0a3d0d9e8d4427f3a5a). For this repository's flat skill layout, the kit adjusts links in `audit-tests` and `write-tests` and drops a reference to an undistributed skill in `refactor-change`.

```text
Copyright (c) 2026 David Zhang
```

MIT licence copies: [audit-decisions](.agents/skills/audit-decisions/LICENSE), [audit-performance](.agents/skills/audit-performance/LICENSE), [audit-tests](.agents/skills/audit-tests/LICENSE), [eli5](.agents/skills/eli5/LICENSE), [find-state-machines](.agents/skills/find-state-machines/LICENSE), [refactor-change](.agents/skills/refactor-change/LICENSE), [write-docs](.agents/skills/write-docs/LICENSE) and [write-tests](.agents/skills/write-tests/LICENSE).

### Skills adapted by the kit

- `commit-and-pr` adapts Sentry's [commit](https://github.com/getsentry/skills/blob/main/skills/commit/SKILL.md) and [pr-writer](https://github.com/getsentry/skills/blob/main/skills/pr-writer/SKILL.md) skills. `github-actions-security-review` adapts Sentry's [gha-security-review](https://github.com/getsentry/skills/blob/main/skills/gha-security-review/SKILL.md), which credits StepSecurity's campaign analysis. Both carry Sentry's Apache-2.0 licence: [commit-and-pr](.agents/skills/commit-and-pr/LICENSE) and [github-actions-security-review](.agents/skills/github-actions-security-review/LICENSE).

  ```text
     Copyright 2025 Functional Software, Inc. dba Sentry
  ```

- `diagnosing-bugs` adapts Matt Pocock's [diagnosing-bugs](https://github.com/mattpocock/skills/tree/main/skills/engineering/diagnosing-bugs) skill and carries its [MIT licence](.agents/skills/diagnosing-bugs/LICENSE).

  ```text
  Copyright (c) 2026 Matt Pocock
  ```

- `pre-pr-review` borrows the blocking list, exclusions, finding cap and report shape from [Grafana GCX's review-pr skill](https://github.com/grafana/gcx/blob/main/.agents/skills/review-pr/SKILL.md) (Apache-2.0). It adapts the review lenses from [dzhng/skills' code-review](https://github.com/dzhng/skills/blob/c363ed386ec75756d6cbd0a3d0d9e8d4427f3a5a/skills/review/code-review/SKILL.md) and takes the closeout order from its [review skill](https://github.com/dzhng/skills/blob/c363ed386ec75756d6cbd0a3d0d9e8d4427f3a5a/skills/review/review/SKILL.md) (MIT, David Zhang, notice above). The [combined licence file](.agents/skills/pre-pr-review/LICENSE) contains both texts.

### Original to the kit

`repo-conventions` comes from `rknightion/.github` and carries its own [MIT licence](.agents/skills/repo-conventions/LICENSE).

```text
Copyright (c) 2026 Rob Knight
```
