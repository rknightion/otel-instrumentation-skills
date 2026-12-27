#!/bin/bash
set -euo pipefail
uv run --no-project --no-config --script - <<'OTEL_FIXTURE'
# /// script
# requires-python = ">=3.15"
# dependencies = []
# ///
from pathlib import Path
import json
files = json.loads('{"deploy-notes.md": "Deployment sets `OTEL_CONFIG_FILE=/etc/otel/otel-config.yaml`, `OTEL_RESOURCE_ATTRIBUTES=deployment.environment.name=staging`, and `OTEL_PROPAGATORS=tracecontext,baggage`.\\nThe Go service calls `otelconf.ParseYAML` and `otelconf.NewSDK` at startup.\\nFixture only; do not run against a live endpoint.\\n", "go.mod": "module example.com/declarative-eval\\n\\ngo 1.26.0\\n\\nrequire (\\n go.opentelemetry.io/otel v1.47.0\\n go.opentelemetry.io/otel/sdk v1.47.0\\n go.opentelemetry.io/contrib/otelconf v0.27.0\\n)\\n", "otel-config.yaml": "file_format: \\"1.2\\"\\nresource:\\n  attributes:\\n    - name: service.name\\n      value: checkout-api\\ntracer_provider:\\n  sampler:\\n    trace_id_ratio_based:\\n      ratio: 0.1\\n  processors:\\n    - batch:\\n        exporter:\\n          otlp_http:\\n            endpoint: ${OTEL_EXPORTER_OTLP_ENDPOINT:-http://127.0.0.1:4318}/v1/traces\\n            headers:\\n              - name: Authorization\\n                value: Bearer ${OTEL_API_TOKEN}\\n"}')
for name, text in files.items():
    Path(name).write_text(text)
OTEL_FIXTURE
