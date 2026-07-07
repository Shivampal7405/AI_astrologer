"""
app/api/adapters/sse_adapter.py
Response adapter for streaming Server-Sent Events (SSE).
"""
import json
import logging
from typing import Any, AsyncGenerator, Dict

logger = logging.getLogger("kundali.sse_adapter")


class SSEResponseAdapter:
    """
    Adapts the async stream of dictionaries yielded by the orchestrator
    into formatted Server-Sent Events (SSE) compliant with modern frontends.
    """

    @staticmethod
    async def stream_response(
        orchestrator_stream: AsyncGenerator[Dict[str, Any], None],
        request_id: str,
    ) -> AsyncGenerator[str, None]:
        """
        Consumes an async stream of event dicts from the orchestrator,
        injects tracing identifiers, and yields standardized SSE strings.
        """
        try:
            async for event_payload in orchestrator_stream:
                event_name = event_payload.get("event")
                data = event_payload.get("data") or {}

                # Inject tracing identifiers into all SSE events for observability
                if isinstance(data, dict):
                    data["request_id"] = request_id

                # Format as structured SSE event
                # event: <event_name>
                # data: <json_string>
                # \n\n is the delimiter for SSE clients to process the message
                sse_lines = f"event: {event_name}\ndata: {json.dumps(data)}\n\n"
                yield sse_lines

        except Exception as exc:
            logger.error("[SSE Adapter] Exception in stream adapter: %s", exc, exc_info=True)
            error_event = {
                "event": "error",
                "data": {
                    "request_id": request_id,
                    "message": "An error occurred while streaming the response.",
                    "error_code": "STREAMING_ERROR",
                }
            }
            yield f"event: {error_event['event']}\ndata: {json.dumps(error_event['data'])}\n\n"
