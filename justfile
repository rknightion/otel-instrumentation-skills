set shell := ["bash", "-euo", "pipefail", "-c"]

# Python 3.15 is pinned in .python-version. Use the locked development environment.
run := "uv run --locked"
py := run + " python"

# List supported tasks.
default:
    @just --list

# Install the locked development dependencies.
setup:
    uv sync --locked

# Format Python and regenerate metadata.
[group('gen')]
fmt: render
    {{ run }} ruff format

# Check Python formatting and deterministic exports without writing them.
[group('check')]
fmt-check:
    {{ run }} ruff format --check
    {{ py }} tools/render_manifests.py --check
    {{ py }} tools/render_evals.py --check

# Lint Python and shell, and validate structure, freshness policy and executable helpers.
[group('check')]
lint:
    shellcheck plugins/otel-instrumentation-skills/scripts/upstream.sh plugins/otel-instrumentation-skills/evals/*/fixture.sh plugins/otel-instrumentation-skills/evals/selection/*/fixture.sh
    {{ run }} ruff check
    {{ py }} tools/check.py

# Check Python types.
[group('check')]
typecheck:
    {{ run }} ty check

# Run deterministic contract tests.
[group('check')]
test:
    {{ py }} -m unittest discover -s tests -v

# Validate the CI verdict with yq v4 and synthetic job results.
[group('check')]
test-ci:
    #!/usr/bin/env bash
    set -euo pipefail
    workflow=.github/workflows/ci.yml
    for job in zizmor pr-metadata; do
        if ! JOB="$job" yq -e '.jobs."ci-success".needs | contains([strenv(JOB)])' "$workflow" >/dev/null; then
            echo "ci-success must wait for $job" >&2
            exit 1
        fi
    done

    verdict=$(yq -N '.jobs."ci-success".steps[] | select(has("run")) | .run' "$workflow")
    expect() {
        local expected=$1 event=$2 zizmor=$3 metadata=$4 actual=fail
        if EVENT_NAME="$event" ZIZMOR_RESULT="$zizmor" PR_METADATA_RESULT="$metadata" \
            CHECK_RESULT=success bash -euo pipefail -c "$verdict"; then
            actual=pass
        fi
        if [[ "$actual" != "$expected" ]]; then
            printf 'Expected %s, got %s (%s, zizmor=%s, pr-metadata=%s)\n' \
                "$expected" "$actual" "$event" "$zizmor" "$metadata" >&2
            return 1
        fi
    }
    expect pass pull_request skipped success
    expect fail pull_request failure success
    expect fail pull_request success success
    expect fail pull_request skipped failure
    expect fail pull_request skipped skipped
    expect pass push success skipped
    expect fail push failure skipped
    expect fail push skipped skipped
    expect fail push success success
    echo 'CI verdict cases passed'

# Run the complete local gate.
[group('check')]
check: fmt-check lint typecheck test

# Generate client manifests from canonical metadata.
[group('gen')]
render:
    {{ py }} tools/render_manifests.py
    {{ py }} tools/render_evals.py

# Run a native live Claude eval with baseline comparison.
[group('check')]
eval case="no-sampling":
    claude plugin eval ./plugins/otel-instrumentation-skills --case '{{ case }}' --runs 1 --judge-model opus --trust-plugin --scaffold --allow-tools WebFetch WebSearch --no-publish --output-dir .local/evals/{{ case }}

# Run the deterministic skill-selection eval suite.
[group('check')]
eval-selection:
    claude plugin eval ./plugins/otel-instrumentation-skills --tag selection --runs 1 --ablation none --trust-plugin --scaffold --no-publish --output-dir .local/evals/selection
