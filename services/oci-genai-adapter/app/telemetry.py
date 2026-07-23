"""Configuracao OpenTelemetry compartilhada pelos servicos do agente.

Exporta traces e logs via OTLP HTTP para o otel-collector (stack
observability-prod), que roteia traces -> Tempo e logs -> Loki. Sem a
variavel OTEL_EXPORTER_OTLP_ENDPOINT (ex.: rodando local, fora do
compose), o servico sobe normalmente sem telemetria.
"""

import logging
import os

from opentelemetry import trace
from opentelemetry._logs import set_logger_provider
from opentelemetry.exporter.otlp.proto.http._log_exporter import OTLPLogExporter
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk._logs import LoggerProvider, LoggingHandler
from opentelemetry.sdk._logs.export import BatchLogRecordProcessor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor


def configurar_telemetria(app) -> None:
    if not os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT"):
        return

    # Resource.create() le OTEL_SERVICE_NAME e OTEL_RESOURCE_ATTRIBUTES do env
    resource = Resource.create()

    provider = TracerProvider(resource=resource)
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    trace.set_tracer_provider(provider)

    logger_provider = LoggerProvider(resource=resource)
    logger_provider.add_log_record_processor(BatchLogRecordProcessor(OTLPLogExporter()))
    set_logger_provider(logger_provider)
    # todo logging.* passa a ir tambem pro Loki, com trace_id/span_id anexados
    logging.getLogger().addHandler(LoggingHandler(logger_provider=logger_provider))

    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

    FastAPIInstrumentor.instrument_app(app, tracer_provider=provider)

    try:
        from opentelemetry.instrumentation.requests import RequestsInstrumentor

        RequestsInstrumentor().instrument(tracer_provider=provider)
    except ImportError:
        pass

    try:
        from opentelemetry.instrumentation.psycopg2 import Psycopg2Instrumentor

        # skip_dep_check: o check da 0.50b0 so reconhece a distribuicao "psycopg2",
        # nao o psycopg2-binary instalado aqui - sem isso a instrumentacao desiste e
        # ainda loga um DependencyConflict que o encoder OTLP nao serializa
        Psycopg2Instrumentor().instrument(tracer_provider=provider, skip_dep_check=True)
    except ImportError:
        pass
