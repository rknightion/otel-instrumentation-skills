package orders

import (
 "context"
 "errors"

 "go.opentelemetry.io/otel"
 "go.opentelemetry.io/otel/attribute"
 "go.opentelemetry.io/otel/codes"
 "go.opentelemetry.io/otel/trace"
)

// Fixture only: traces are exported; no OpenTelemetry Logs pipeline is configured yet.
func Charge(ctx context.Context, orderID string) error {
 _, span := otel.Tracer("orders").Start(ctx, "orders.charge")
 defer span.End()

 span.AddEvent("payment.attempt", trace.WithAttributes(attribute.String("order.id", orderID)))
 err := errors.New("gateway timeout")
 span.RecordError(err)
 span.SetStatus(codes.Error, err.Error())
 return err
}
