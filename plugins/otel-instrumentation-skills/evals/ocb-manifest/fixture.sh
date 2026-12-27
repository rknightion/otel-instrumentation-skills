#!/bin/bash
set -euo pipefail
uv run --no-project --no-config --script - <<'OTEL_FIXTURE'
# /// script
# requires-python = ">=3.15"
# dependencies = []
# ///
from pathlib import Path
import json
files = json.loads('{"build-notes.md": "Build command used in CI:\\n`ocb --config builder-config.yaml`\\n\\nToolchain target: `ocb` 0.167.0, Go 1.26.0, linux/amd64 and linux/arm64 container images.\\nFixture only; do not run as a production build.\\n", "builder-config.yaml": "dist:\\n  name: otelcol-custom\\n  description: Custom Collector with local enrichment processor\\n  output_path: ./_build\\n  version: 0.167.0\\n\\nreceivers:\\n  - gomod: go.opentelemetry.io/collector/receiver/otlpreceiver v0.167.0\\n\\nprocessors:\\n  - gomod: github.com/open-telemetry/opentelemetry-collector-contrib/processor/transformprocessor v0.167.0\\n  - gomod: github.com/open-telemetry/opentelemetry-collector-contrib/processor/k8sattributesprocessor v0.165.1\\n  - gomod: example.com/acme/tenantprocessor v0.1.0\\n\\nexporters:\\n  - gomod: go.opentelemetry.io/collector/exporter/otlphttpexporter v0.167.0\\n\\nproviders:\\n  - gomod: go.opentelemetry.io/collector/confmap/provider/envprovider v0.167.0\\n  - gomod: go.opentelemetry.io/collector/confmap/provider/fileprovider v0.167.0\\n\\nreplaces:\\n  - example.com/acme/tenantprocessor => ./tenantprocessor\\n  - go.opentelemetry.io/collector/component => go.opentelemetry.io/collector/component v0.165.0\\n"}')
for name, text in files.items():
    Path(name).write_text(text)
OTEL_FIXTURE
