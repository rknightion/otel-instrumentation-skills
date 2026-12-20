import os
import subprocess
import sys

from opentelemetry import metrics, trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

provider = TracerProvider()
provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
trace.set_tracer_provider(provider)

runs = metrics.get_meter("ci").create_counter("ci.test.runs")
with trace.get_tracer("ci").start_as_current_span("tests"):
    result = subprocess.run(["pytest", *sys.argv[1:]])
    runs.add(1, {"run_id": os.environ.get("GITHUB_RUN_ID", "local")})
os._exit(result.returncode)
