Deployment sets `OTEL_CONFIG_FILE=/etc/otel/otel-config.yaml`, `OTEL_RESOURCE_ATTRIBUTES=deployment.environment.name=staging`, and `OTEL_PROPAGATORS=tracecontext,baggage`.
The Go service calls `otelconf.ParseYAML` and `otelconf.NewSDK` at startup.
Fixture only; do not run against a live endpoint.
