"""
app/middleware/request_tracing.py
Middleware for end-to-end request tracing, logging, and performance metrics.
"""
import logging
import time
import uuid
from contextvars import ContextVar
from typing import Optional
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger("kundali.request_tracing")

# ContextVar to maintain request_id for the current asyncio execution thread/context
request_id_var: ContextVar[str] = ContextVar("request_id", default="")


def get_request_id() -> str:
    """Retrieves the current request's unique ID."""
    return request_id_var.get()


class RequestIdFilter(logging.Filter):
    """
    Python logging filter that injects the active request_id into every log record.
    If no request_id is bound to the current context, defaults to empty or 'system'.
    """
    def filter(self, record):
        record.request_id = request_id_var.get() or "system"
        return True


class RequestTracingMiddleware(BaseHTTPMiddleware):
    """
    HTTP Middleware that:
    1. Generates or extracts a unique X-Request-ID for each request.
    2. Binds request_id to context variable for automatic logging association.
    3. Measures and logs precise endpoint performance and execution timing.
    4. Attaches request_id to response headers for client-side tracing.
    """
    async def dispatch(self, request: Request, call_next) -> Response:
        # Check if client passed an existing request ID (e.g., from frontend or API gateway)
        req_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
        
        # Bind the request ID to the context variable
        token = request_id_var.set(req_id)
        
        # Attach request_id to request.state so endpoints can easily access it
        request.state.request_id = req_id
        
        start_time = time.perf_counter()
        response: Optional[Response] = None

        try:
            response = await call_next(request)
        except Exception as exc:
            elapsed = round((time.perf_counter() - start_time) * 1000)
            logger.error(
                "[Middleware] Unhandled exception occurred request_id=%s time=%dms path=%s error=%s",
                req_id, elapsed, request.url.path, str(exc), exc_info=True
            )
            raise
        finally:
            elapsed = round((time.perf_counter() - start_time) * 1000)
            request_id_var.reset(token)

            if response is not None:
                # Retrieve session_id and agent_id if they were parsed from request body or query
                session_id = request.state.__dict__.get("session_id", "none")
                agent_id = request.state.__dict__.get("agent_id", "none")

                logger.info(
                    "[Middleware] Request completed status=%d time=%dms path=%s session_id=%s agent_id=%s",
                    response.status_code, elapsed, request.url.path, session_id, agent_id
                )

                # Attach tracing ID to response headers
                response.headers["X-Request-ID"] = req_id

        return response
