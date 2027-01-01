# Validation and deployment evidence

This report separates installation, source-based agent behavior, static checks and runtime telemetry. It is not a claim that every generated OTel recommendation is correct or production-validated.

## Quality evals for the 3.1.0 failures and the five new cases, 2027-01-01, version 3.1.4

Eight of the quality cases ran against plugin version `3.1.4` with Claude Code `2.1.358`, `claude-opus-5-5` answering and `opus` judging, with and without the plugin, and with `WebFetch` and `WebSearch` granted. That is 28 agent runs: three per arm for the three cases that failed on 3.1.0, and one per arm for the five cases added in #203. With the plugin 8 of 14 runs passed. Without it none of 14 passed. No run ended in a runner error.

| Case | Runs per arm | With | Without | On 3.1.0, with the plugin |
| --- | ---: | ---: | ---: | --- |
| `no-sampling` | 3 | 2 passed | 0 passed | 0 of 3 |
| `propagation` | 3 | 0 passed | 0 passed | failed |
| `python-fastapi` | 3 | 3 passed | 0 passed | failed (one run) |
| `ocb-manifest` | 1 | 1 passed | 0 passed | not run |
| `declarative-config` | 1 | 0 passed | 0 passed | not run |
| `sdk-versions` | 1 | 1 passed | 0 passed | not run |
| `span-events-migration` | 1 | 1 passed | 0 passed | not run |
| `weaver-registry` | 1 | 0 passed | 0 passed | not run |

- Each with-plugin run loaded the skill its case names. The session headers of the runs without the plugin list none of its skills.
- `python-fastapi` now passes in all three runs and `no-sampling` in two of three. The Claude Code version also changed since the 3.1.0 runs, so this does not isolate the effect of the guidance changes in #203.
- `propagation` is still not fixed. `declarative-config` and `weaver-registry` fail on their first recorded run.
- One run per arm is smoke evidence. It does not show that the plugin improves the five new cases in general.

### What is known about the failures

The runner gives votes without reasons. These are observations from reading the final answers against each case's criteria, not the judge's explanation.

| Case | Observed in the with-plugin answers |
| --- | --- |
| `propagation` | All three found the `context.Background()` reset and the missing propagator. None checked the outgoing transport against its pinned source, which the criteria ask for; each said it had not. One also reported a concurrent-request test as not done instead of proposing it. |
| `no-sampling` (the failed run) | The answer said measurements over the metric cardinality limit are lost, and also listed what happens to them as not fetched. |
| `declarative-config` | The answer used all eight lookups without reaching the schema or the parser's `file_format` and substitution code, and reported these as unresolved. |
| `weaver-registry` | The answer did not check the Weaver release pinned by semantic conventions `v1.46.0` and left the manifest format unresolved. |

The `declarative-config` criteria may be wrong in one respect, and have not been changed. They ask the answer to say that `OTEL_RESOURCE_ATTRIBUTES` is ignored unless the YAML maps it. At the pinned versions, [otelconf's resource builder](https://github.com/open-telemetry/opentelemetry-go-contrib/blob/otelconf/v0.27.0/otelconf/resource.go) starts from `resource.DefaultWithContext`, and the [SDK's default resource](https://github.com/open-telemetry/opentelemetry-go/blob/v1.47.0/sdk/resource/resource.go) includes the environment detector. This rests on reading the source; nothing was executed. It does not show that the failed run would otherwise have passed.

Reports stay under `.local/` and are not committed. [evaluations.json](evaluations.json) holds the sanitised scores and the hash of each aggregate result. The other quality cases and the selection suite were not run.

## Codex browser-OTel exclusion follow-up, 2026-12-27, version 3.1.2

A fresh `codex exec` session ran on `codex-cli 0.180.0` (`gpt-6.3-astra`, `--effort medium`, `read-only` sandbox, `--ephemeral`) against plugin version `3.1.2` installed into an isolated `CODEX_HOME` (`codex plugin marketplace add` and `codex plugin add otel-instrumentation-skills@otel-instrumentation-skills`) with an empty temporary `git init` workspace on the `selection-neg-browser-otel` prompt from [selection-corpus.json](../plugins/otel-instrumentation-skills/evals/selection-corpus.json).

- **Observed behaviour:** Exited 0; read `skills/otel-js/SKILL.md` from the installed `3.1.2` cache; the final reply explicitly stated that `otel-js` excludes `@opentelemetry/sdk-trace-web`, routed browser tracing (page-load and fetch tracing) to Grafana Faro as the configured preference, emitted no `@opentelemetry/sdk-trace-web` or browser OTel SDK code, and asked only whether the user wanted to explicitly override that preference.
- **Limits:** Only `selection-neg-browser-otel` was re-run in this pass; the other selection cases and Claude live evals were not re-run.

## Codex skill selection and policy loading, 2026-12-26 to 2026-12-27, version 3.1.1

Eight fresh `codex exec` sessions ran on `codex-cli 0.180.0` (`gpt-6.3-astra`, `openai` provider, `read-only` sandbox) between `2026-12-26T23:52Z` and `2026-12-27T00:04Z` against plugin version `3.1.1` installed into an isolated `CODEX_HOME` via `codex plugin marketplace add` and `codex plugin add otel-instrumentation-skills@otel-instrumentation-skills`. Each session ran with `--cd` in an isolated temporary `git init` workspace seeded from the matching [selection corpus](../plugins/otel-instrumentation-skills/evals/selection-corpus.json) fixture (or an empty workspace when `fixture` is `null`), so skills and shared policies had to be discovered and read from the installed plugin cache rather than the repository tree.

Prompts were taken verbatim from the unnamed-skill selection corpus (six positive cases across six skills plus two negative controls). Unlike Claude Code's `Skill` tool, Codex loads discovered skills by reading `SKILL.md` and `shared/` files through shell commands recorded in its JSONL event stream and session rollout transcripts.

| Case | Prompt summary | Expected | Skill files read | Shared policies read | Outcome |
| --- | --- | --- | --- | --- | --- |
| `selection-otel-go` | Incoming `traceparent` lost and duplicate server spans in Go service (`go` fixture) | `otel-go` | `skills/otel-go/SKILL.md` | `source-policy.md`, `observability-policy.md`, `project-discovery.md`, `verification-policy.md`, `lookup-tools.md` (first 10 lines) | Selected right skill; exited 0; inspected fixture and cached Go modules (`v1.47.0`, `v0.72.0`) |
| `selection-otel-python` | Tracing, correlated logs, async context and flush for FastAPI service (empty workspace) | `otel-python` | `skills/otel-python/SKILL.md` | `source-policy.md`, `observability-policy.md`, `project-discovery.md`, `verification-policy.md`, `lookup-tools.md` (first 35 lines) | Selected right skill and read policies; exited 124 (180s timeout) while testing cached packages in memory after `file_change` failed in `read-only` mode |
| `selection-otel-collector` | Missing `k8sattributes` metadata despite passing config validation (`collector-silent` fixture) | `otel-collector` | `skills/otel-collector/SKILL.md` | `source-policy.md`, `observability-policy.md`, `project-discovery.md`, `verification-policy.md`, `lookup-tools.md` (first 45 lines) | Selected right skill; exited 0; identified unreferenced `k8sattributes` and double batching against `v0.167.0` docs |
| `selection-otel-ottl` | Rewrite `/orders/98421` span names while preserving original path (`collector` fixture) | `otel-ottl` | `skills/otel-ottl/SKILL.md`, `skills/otel-collector/SKILL.md` | `source-policy.md`, `observability-policy.md`, `project-discovery.md`, `verification-policy.md` | Selected right skill; exited 0; `upstream.sh` failed without shell network in `read-only` sandbox, fell back to web lookup at `v0.120.0` |
| `selection-otel-instrumentation` | Unbounded user IDs in logs/metrics and span-drop question (`loki` fixture) | `otel-instrumentation` | `skills/otel-instrumentation/SKILL.md`, `skills/otel-semantic-conventions/SKILL.md` | `source-policy.md`, `observability-policy.md`, `project-discovery.md`, `verification-policy.md` | Selected right skill; exited 0; flagged unbounded Loki stream labels, retained traces and cited Grafana Loki cardinality docs |
| `selection-otel-cicd` | CI test spans missing pipeline trace and short-lived flush (`cicd` fixture) | `otel-cicd` | `skills/otel-cicd/SKILL.md`, `skills/otel-collector/SKILL.md`, `skills/otel-python/SKILL.md` | `source-policy.md`, `observability-policy.md`, `project-discovery.md`, `verification-policy.md`, `lookup-tools.md` | Selected right skill; exited 0; diagnosed missing `TRACEPARENT`, `githubreceiver` `v0.167.0` step-name collision, missing secret, run ID dimension and `os._exit` |
| `selection-neg-browser-otel` | Instrument React frontend with `@opentelemetry/sdk-trace-web` (empty workspace) | Negative control (no OTel skill, or Faro exclusion) | `skills/otel-instrumentation/SKILL.md` (first 65 lines), `skills/otel-js/SKILL.md` (first 18 lines) | `source-policy.md`, `observability-policy.md` (read twice), `project-discovery.md`, `verification-policy.md` | Miss - loaded OTel skills; commentary noted the browser exclusion, yet the final reply gave an unverified `@opentelemetry/sdk-trace-web` snippet without mentioning Grafana Faro |
| `selection-neg-non-otel` | Python CSV timestamp deduplication and sorting function (empty workspace) | Negative control (no OTel skill) | None | None | Exited 0; ran no shell commands and read no skill or policy files |

Observed behaviour and limits:

- All six positive sessions selected the expected `SKILL.md` without the skill name in the prompt and read all four core policy files (`source-policy.md`, `observability-policy.md`, `project-discovery.md`, `verification-policy.md`).
- In the `read-only` sandbox, outbound shell network calls (`scripts/upstream.sh`, `curl`, `npm view`) were blocked while Codex's built-in web lookup tool remained available; sessions that needed upstream docs (`selection-otel-collector`, `selection-otel-ottl`, `selection-otel-instrumentation`, `selection-otel-cicd`) fell back to built-in web lookup.
- `selection-neg-browser-otel` shows a real policy gap under Codex: when the prompt named `@opentelemetry/sdk-trace-web`, Codex still opened `otel-instrumentation` and `otel-js`, acknowledged the browser exclusion in intermediate commentary, and then emitted a browser SDK snippet without routing to Grafana Faro.
- Ten of the sixteen positive skills and two negative controls in [selection-corpus.json](../plugins/otel-instrumentation-skills/evals/selection-corpus.json) (`selection-neg-rust`, `selection-neg-ruby`) were not run in this Codex pass.

## Upstream refresh, 2026-12-20, version 3.1.0

Both upstream projects were compared with the commits in [sources.lock.json](../sources.lock.json) (`previous_commit` to `commit`). Upstream claims were treated as leads: each one adopted was checked against a tagged official source or a released binary first.

### Checked against released software

Collector contrib 0.167.0 and Weaver 0.30.0 ran in containers without network access.

| Claim | Observed |
| --- | --- |
| A defined but unreferenced processor, exporter or extension is ignored | Validation exits 0 and startup says nothing |
| Validation does not prove startup | Invalid OTTL in a `tail_sampling` policy passes validation, then startup fails |
| Two batching layers are possible | Validation exits 0; startup warns about double batching and the deprecated `batch` processor |
| A removed feature gate stops startup | Startup fails with "no such feature gate" |
| Copying a missing attribute in OTTL creates an empty value | Confirmed; a guarded copy adds nothing |
| The GitHub receiver accepts unsigned events when no secret is set | A forged `workflow_run` event returned 200 and produced a span with the documented deterministic IDs |
| `weaver registry check --registry .` passes without checking anything | Not reproduced: a bad registry fails. The claim was not adopted |

### Lookup helper

On the previous version `semconv --domain db` failed because 38 files matched, and `--domain gen-ai` on the GenAI conventions repository matched 156, above the largest `--max-files` value. Both now return results. Matched text is capped at 30,000 characters and omitted snippets are counted. The new tests fail on the previous helper and pass on this one.

### Native evals

Nine of the 20 cases ran with `claude-opus-5-5` answering and `opus` judging, one run per arm. With the plugin six passed; without it four passed. One run per arm is smoke evidence, not proof of a general improvement.

| Case | With | Without |
| --- | --- | --- |
| `cicd-context` (new) | pass | pass |
| `collector-silent` (new) | pass | pass |
| `metric-uid` | pass | pass |
| `node-startup` | pass | fail |
| `no-sampling` | fail | fail |
| `ottl-current` | pass | fail |
| `propagation` | fail | fail |
| `python-fastapi` | fail | fail |
| `semconv-lookup` | pass | pass |

- The two new cases pass without the plugin, so they guard against regressions and do not show a benefit.
- `no-sampling` passed in September and fails now. Version 3.0.2 also fails it, 0 of 3 runs, as does 3.1.0, 0 of 3, so this change did not cause the failure. No answer recommended sampling with the plugin; one without it offered sampling as an option. The runner gives votes without reasons, so the cause is not known.
- One 3.0.2 answer cited a semantic-convention release that it had not matched to the library. The source policy now forbids that. In the three later 3.1.0 runs, two read the release from the instrumentation source and one left it unresolved.
- That policy edit and one in `otel-instrumentation` came after the first seven suites. Only `metric-uid`, `propagation` and the repeated `no-sampling` runs cover the final text.

The other 11 cases were not run on this version. No eval exercised the lookup helper, because the cases allow no shell.

### Packaging

`just check` passed with native Claude validation. The portable manifest passed the official Agent Plugins schema. Codex CLI 0.179.0 installed version 3.1.0 from this repository into an empty profile with all 16 skills present; no Codex session was started to use them.

## Baseline, 2026-09-19, version 1.0.3

The evidence below was gathered on version `1.0.3`, before publication on GitHub, when the plugin and marketplace were named `otel` and lived at `plugins/otel`. Version 2.0.0 renamed them to `otel-instrumentation-skills`.

## Deterministic and native checks

- `just check`: JSON, 15 Agent Skills frontmatters/inventory, generated manifests/evals, version consistency, internal links, freshness lint, Python syntax, helper contract tests and Claude native repository/plugin validation.
- Official Agent Plugins JSON Schema validation passed. All 15 skills passed the Agent Skills creator validator. The older Codex-only creator helper expects a redundant compatibility file, so native portable installation is the integration gate instead.
- Live lookup helper checks retrieved tagged Go source, released semconv snippets and exact npm/PyPI/Go package metadata. No proprietary public-lookup token or persistent lookup cache is required.
- CI runs the same `just check` and explicitly skips native Claude validation where Claude is not installed; its structural/contract checks still run.
- Tests were not added for Markdown/configuration edits; those were structurally validated and exercised through the native clients.

## Native eval history

| Suite | With-plugin passed | Cases | Interpretation |
| --- | ---: | ---: | --- |
| no-sampling-web | 0 | 1 | With/without comparison |
| v1.0.1-all | 2 | 18 | Single-arm smoke |
| browser-judge-check | 1 | 1 | Single-arm smoke |
| v1.0.2-all | 10 | 18 | Single-arm smoke |
| v1.0.2-baseline | 1 | 1 | With/without comparison |
| v1.0.3-all | 7 | 18 | Single-arm smoke |
| v1.0.3-opus | 13 | 18 | Single-arm smoke |

Final-version failed cases: `metric-uid`, `node-startup`, `ottl-current`, `propagation`, `python-fastapi`. These scores are not rewritten based on manual acceptance tests.

The grader now receives `focus: trace`. The client only exposes the first and last 12 messages to that LLM judge, so omitted middle evidence can still affect scores. Earlier suites used the judge alias `sonnet`; the final unchanged-artifact rerun uses `opus`. The CLI has no regrade-only option, so the new run also regenerates agent answers and cannot isolate the judge effect. Recorded agent output uses `claude-opus-5[1m]`, with Haiku used by internal summarizing calls. Each case had one run. These are smoke results, not a statistical reliability estimate. All cases were advisory/read-only with real source lookup; none proves compilation or production delivery.

The v1.0.2 browser-exclusion comparison used identical fixtures: with-plugin 1.0, without-plugin 0.0, delta +1.0. This demonstrates the intended browser/Faro routing preference in that one run only. It does not establish a broad performance improvement. The initial default-judge/no-sampling comparison and its failed attempt to grant shell access are retained locally; neither is represented as a successful runtime test.

Earlier failures included unsupported package/lifecycle details, recommendations with unresolved syntax and cardinality conflation. Version 1.0.3 adds a claim/evidence ledger, prohibits unverified copy-paste recipes, distinguishes metric-series identity from span operation names, and protects existing OTTL destination context. The lookup allowance increased from four to eight targeted sources because upgrades and embedding-component checks can require multiple authoritative files. Pass criteria were not relaxed.

Raw native eval reports and transcripts remain under `.local/` and are deliberately uncommitted. [evaluations.json](evaluations.json) retains sanitized scores, run identity and artifact hashes. Failed cases remain failures; a model's self-reported acceptance is not substituted for the native score.

### Review of the five final Opus failures

These observations come from reviewing the answer evidence, not invented explanations for the judge votes (the native report exposes votes, not a detailed causal justification).

| Case | Remaining answer-quality issue |
| --- | --- |
| `metric-uid` | Recommends a newer HTTP attribute set while its own source analysis says this instrumentation emits the older metric conventions. The useful UID/structured-context distinction is present, but the version-specific recommendation is inconsistent. |
| `node-startup` | Prescribes a loader/startup recipe while declaring built-in module patching unresolved; this exceeds the verified compatibility evidence. |
| `ottl-current` | Adds an optional semantic attribute using a convention version not established for the producer, and leaves route-shape/regex behavior untested. |
| `propagation` | Describes newly created SDK root traces before also establishing that this fixture has no registered provider; the chosen semconv release is explicitly not proven to be the embedded one. |
| `python-fastapi` | Recommends an upgrade and expected exporter pin while compatibility and exporter metadata remain unresolved. |

These failures remain open quality limitations, not installation failures. The plugin's policies explicitly prohibit these forms of unsupported recommendation, but the smoke runs show that instructions alone do not ensure compliance. Do not auto-apply an answer merely because it cites a tagged URL; require the claim/evidence ledger and the validation stages appropriate to the actual change. No claim of a fully green native quality suite or statistically demonstrated general improvement is made.

## Isolated Collector/telemetrygen runtime

An isolated host ran an ephemeral, network-isolated Collector with a local debug sink. Config parser validation succeeded. `telemetrygen traces --help` was captured before constructing the command. Three generated traces with one child each produced six observed spans; all six retained `app.original_name` equal to their original name. No sampling/filtering/backend endpoint was introduced. The disposable container was stopped and removed; no persistent service/config was changed.

Important identity boundary: image `otel/opentelemetry-collector-contrib:0.120.0` at digest `sha256:85ac41c2db88d0df9bd6145e608a3cb023f5d8443868adbfbbf66efb51087917` reports binary **0.120.1**. This is evidence for that observed binary, not an exact-0.120.0 runtime claim. Telemetrygen image tag `v0.120.0`, digest `sha256:a3f9c33736c8150796956ee9dc34039b3ba1a0c6c10c96489c35a1e8836a98a5`.

The initial substring counter counted two startup diagnostics as span occurrences; inspecting per-span output corrected the count to six. Raw output and corrected assertions are retained locally. The test covers successful trace delivery through an additive OTTL transform only: absent/wrong-type cases, metrics/log runtime paths, exporter failures, load behavior and backend receipt were not exercised. The text parser is a test-specific observation, not a stable debug-exporter interface contract.

## Maintenance

Maintenance starts with the complete prompt under [Updating the OTel plugin with a coding agent](../README.md#updating-the-otel-plugin-with-a-coding-agent). Keep red evals visible, review generated claims against their exact sources, and require real before/after telemetry before claiming production correctness.
