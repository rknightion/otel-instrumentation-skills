---
name: otel-cicd
description: "Instrument or troubleshoot OpenTelemetry for CI/CD pipelines: pipeline, job and step traces, TRACEPARENT context into build tools, webhook receivers, CI/CD and VCS conventions, and flush in short-lived jobs."
license: Apache-2.0
---

# otel-cicd

Read [source policy](../../shared/source-policy.md), [observability policy](../../shared/observability-policy.md), [project discovery](../../shared/project-discovery.md) and [verification policy](../../shared/verification-policy.md) before acting. These paths resolve from this SKILL.md inside the installed plugin; do not resolve them from the user's working directory. Read them once per task and reuse them across specialist skills.

1. Find who creates the pipeline, job and step spans today: the CI platform's own export, a Collector webhook receiver, or a wrapper inside the job. Give each level one owner. Adding a second source produces a parallel trace, not a better one.
2. For a webhook receiver, read its README, configuration validation and ID code at the deployed tag. Establish which events it needs, which settings are mandatory even when unused, what it does when the webhook secret is absent, and how it names the service. Treat an endpoint without signature checking as open to forged pipelines.
3. Decide how spans made inside a job find their parent. Some receivers derive trace and span IDs from values the job can read, so the job can compute the same parent; match the deployed scheme, its feature gates and its uniqueness rules for job and step names. Others use a value known only after the run ends, so in-job spans cannot join that trace: say so and correlate by run attributes or links instead.
4. Pass context to child processes with the environment-variable carrier in the current specification. Check that each tool reads it; a tool that does not starts its own root. Set a new parent for each child operation instead of reusing one exported value for the whole job. Never put credentials in trace context or baggage.
5. Resolve CI/CD and VCS names, span kinds, results and status from the selected semantic-convention release. Run identity belongs on the resource, so a long-lived exporter needs a separate resource per run. Keep run IDs, commit hashes and change numbers off metric dimensions. Runner names are often unique per registration: group metrics by pool or label set.
6. Treat a job as a short-lived process. End spans and flush before exit, with a bounded timeout. A telemetry failure must not fail the build, and a wrapper must return the wrapped command's exit status. Expect cancelled and timed-out jobs to lose their last batch.
7. Keep exporter credentials out of logs and away from untrusted changes such as fork builds. Command lines and environment dumps can hold secrets, so do not record them as attributes by default.
8. Verify with one successful, one failed, one cancelled and one re-run pipeline. Check the parent chain, queue time, result and status, and that a re-run attempt is distinct. Job events can arrive before the run completes, so a missing root can be a trace still in progress: wait for the run event before calling it lost.

Sources: https://github.com/open-telemetry/semantic-conventions for CI/CD and VCS conventions, https://github.com/open-telemetry/opentelemetry-specification for environment-variable carriers and https://github.com/open-telemetry/opentelemetry-collector-contrib for receivers. Use otel-collector for the receiving pipeline and the language specialist for code run inside the job.
