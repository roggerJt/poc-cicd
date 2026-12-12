"""Instrumentación Prometheus mínima para el microservicio.

Se replica en cada servicio de forma deliberada para evitar dependencias
compartidas entre microservicios (principio de despliegue independiente).
"""

import os
import time

from fastapi import FastAPI, Request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from starlette.responses import Response

APP_VERSION = os.getenv("APP_VERSION", "dev")
APP_COLOR = os.getenv("APP_COLOR", "local")

REQUESTS = Counter(
    "http_requests_total",
    "Total de solicitudes HTTP atendidas",
    ["service", "method", "route", "status", "version", "color"],
)
LATENCY = Histogram(
    "http_request_duration_seconds",
    "Duración de las solicitudes HTTP",
    ["service", "method", "route", "version", "color"],
)


def instrument(app: FastAPI, service_name: str) -> None:
    """Registra el middleware de métricas y el endpoint /metrics."""

    @app.middleware("http")
    async def _metrics_middleware(request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        route = request.scope.get("route")
        route_path = getattr(route, "path", "no_route")
        elapsed = time.perf_counter() - start
        LATENCY.labels(service_name, request.method, route_path, APP_VERSION, APP_COLOR).observe(elapsed)
        REQUESTS.labels(
            service_name, request.method, route_path, str(response.status_code), APP_VERSION, APP_COLOR
        ).inc()
        return response

    @app.get("/metrics", include_in_schema=False)
    def metrics() -> Response:
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
