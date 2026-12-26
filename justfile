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
    shellcheck plugins/otel-instrumentation-skills/scripts/upstream.sh plugins/otel-instrumentation-skills/evals/*/fixture.sh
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

