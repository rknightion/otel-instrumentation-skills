#!/bin/bash
set -euo pipefail
uv run --no-project --no-config --script - <<'OTEL_FIXTURE'
# /// script
# requires-python = ">=3.15"
# dependencies = []
# ///
from pathlib import Path
import json
files = json.loads('{"ci-workflow.yml": "name: ci\\non: [push]\\njobs:\\n  test:\\n    runs-on: ubuntu-latest\\n    steps:\\n      - name: Run tests\\n        env:\\n          OTEL_EXPORTER_OTLP_ENDPOINT: http://127.0.0.1:4318\\n        run: python ci_tests.py\\n      - name: Run tests\\n        env:\\n          OTEL_EXPORTER_OTLP_ENDPOINT: http://127.0.0.1:4318\\n        run: python ci_tests.py --integration\\n", "ci_tests.py": "import os\\nimport subprocess\\nimport sys\\n\\nfrom opentelemetry import metrics, trace\\nfrom opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter\\nfrom opentelemetry.sdk.trace import TracerProvider\\nfrom opentelemetry.sdk.trace.export import BatchSpanProcessor\\n\\nprovider = TracerProvider()\\nprovider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))\\ntrace.set_tracer_provider(provider)\\n\\nruns = metrics.get_meter(\\"ci\\").create_counter(\\"ci.test.runs\\")\\nwith trace.get_tracer(\\"ci\\").start_as_current_span(\\"tests\\"):\\n    result = subprocess.run([\\"pytest\\", *sys.argv[1:]])\\n    runs.add(1, {\\"run_id\\": os.environ.get(\\"GITHUB_RUN_ID\\", \\"local\\")})\\nos._exit(result.returncode)\\n", "collector.yaml": "receivers:\\n  github:\\n    webhook:\\n      endpoint: 0.0.0.0:19418\\n      path: /events\\n      service_name: github-actions\\n    scrapers:\\n      scraper:\\n        github_org: example\\n  otlp:\\n    protocols:\\n      http:\\n        endpoint: 127.0.0.1:4318\\nexporters:\\n  debug:\\n    verbosity: detailed\\nservice:\\n  pipelines:\\n    traces:\\n      receivers: [github, otlp]\\n      exporters: [debug]\\n", "identity.json": "{\\"distribution\\": \\"otel/opentelemetry-collector-contrib\\", \\"version\\": \\"0.167.0\\", \\"python_sdk\\": \\"1.46.2\\", \\"deployed\\": \\"fixture only; not a live deployment\\"}"}')
for name, text in files.items():
    Path(name).write_text(text)
OTEL_FIXTURE
