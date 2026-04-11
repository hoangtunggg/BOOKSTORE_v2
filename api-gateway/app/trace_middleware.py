import logging
import time
import uuid

from .metrics_store import record_routing


logger = logging.getLogger(__name__)


class TraceContextMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        trace_id = request.headers.get('X-Trace-Id') or str(uuid.uuid4())
        request.trace_id = trace_id
        start = time.perf_counter()

        response = self.get_response(request)

        latency_ms = (time.perf_counter() - start) * 1000.0
        response['X-Trace-Id'] = trace_id
        record_routing(response.status_code, latency_ms)
        logger.info(
            'trace_id=%s service=api-gateway path=%s method=%s status=%s latency_ms=%.2f',
            trace_id,
            request.path,
            request.method,
            response.status_code,
            latency_ms,
        )
        return response
