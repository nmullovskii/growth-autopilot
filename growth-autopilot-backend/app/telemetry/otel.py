import logging
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter

logger = logging.getLogger(__name__)

_tracer: trace.Tracer | None = None


def setup_telemetry(otel_endpoint: str) -> None:
    global _tracer
    try:
        provider = TracerProvider()
        exporter = OTLPSpanExporter(endpoint=otel_endpoint, insecure=True)
        provider.add_span_processor(BatchSpanProcessor(exporter))
        trace.set_tracer_provider(provider)
        _tracer = trace.get_tracer("growth-autopilot")
        logger.info("OpenTelemetry configured: endpoint=%s", otel_endpoint)
    except Exception as e:
        logger.warning("OpenTelemetry setup failed (non-fatal): %s", e)
        _tracer = trace.get_tracer("growth-autopilot")


def get_tracer() -> trace.Tracer:
    global _tracer
    if _tracer is None:
        _tracer = trace.get_tracer("growth-autopilot")
    return _tracer
