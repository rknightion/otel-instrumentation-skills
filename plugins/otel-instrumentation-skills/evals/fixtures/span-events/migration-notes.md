A teammate read that span events are deprecated and asked to migrate all `span.RecordError` and `span.AddEvent` calls to OpenTelemetry log records right away.
Currently only trace export is wired in production; no OTel LoggerProvider or logs pipeline is deployed yet, and alerting queries read span error status and exception events.
