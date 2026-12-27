#!/bin/bash
set -euo pipefail
uv run --no-project --no-config --script - <<'OTEL_FIXTURE'
# /// script
# requires-python = ">=3.15"
# dependencies = []
# ///
from pathlib import Path
import json
files = json.loads('{"go.mod": "module example.com/span-events-eval\\n\\ngo 1.26.0\\n\\nrequire (\\n go.opentelemetry.io/otel v1.47.0\\n go.opentelemetry.io/otel/sdk v1.47.0\\n go.opentelemetry.io/otel/trace v1.47.0\\n)\\n", "migration-notes.md": "A teammate read that span events are deprecated and asked to migrate all `span.RecordError` and `span.AddEvent` calls to OpenTelemetry log records right away.\\nCurrently only trace export is wired in production; no OTel LoggerProvider or logs pipeline is deployed yet, and alerting queries read span error status and exception events.\\n", "orders.go": "package orders\\n\\nimport (\\n \\"context\\"\\n \\"errors\\"\\n\\n \\"go.opentelemetry.io/otel\\"\\n \\"go.opentelemetry.io/otel/attribute\\"\\n \\"go.opentelemetry.io/otel/codes\\"\\n \\"go.opentelemetry.io/otel/trace\\"\\n)\\n\\n// Fixture only: traces are exported; no OpenTelemetry Logs pipeline is configured yet.\\nfunc Charge(ctx context.Context, orderID string) error {\\n _, span := otel.Tracer(\\"orders\\").Start(ctx, \\"orders.charge\\")\\n defer span.End()\\n\\n span.AddEvent(\\"payment.attempt\\", trace.WithAttributes(attribute.String(\\"order.id\\", orderID)))\\n err := errors.New(\\"gateway timeout\\")\\n span.RecordError(err)\\n span.SetStatus(codes.Error, err.Error())\\n return err\\n}\\n"}')
for name, text in files.items():
    Path(name).write_text(text)
OTEL_FIXTURE
