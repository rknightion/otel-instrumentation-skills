#!/bin/bash
set -euo pipefail
uv run --no-project --no-config --script - <<'OTEL_FIXTURE'
# /// script
# requires-python = ">=3.15"
# dependencies = []
# ///
from pathlib import Path
import json
files = json.loads('{"config.yaml": "receivers:\\n  otlp:\\n    protocols:\\n      http:\\n        endpoint: 127.0.0.1:4318\\nprocessors:\\n  k8sattributes:\\n    auth_type: serviceAccount\\n    extract:\\n      metadata: [k8s.pod.name, k8s.namespace.name]\\n  batch:\\n    timeout: 5s\\nexporters:\\n  otlp_http:\\n    endpoint: http://127.0.0.1:4320\\n    sending_queue:\\n      batch:\\n        flush_timeout: 5s\\nservice:\\n  pipelines:\\n    traces:\\n      receivers: [otlp]\\n      processors: [batch]\\n      exporters: [otlp_http]\\n", "identity.json": "{\\"distribution\\": \\"otel/opentelemetry-collector-contrib\\", \\"version\\": \\"0.167.0\\", \\"deployed\\": \\"fixture only; not a live deployment\\"}"}')
for name, text in files.items():
    Path(name).write_text(text)
OTEL_FIXTURE
