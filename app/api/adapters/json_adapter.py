"""
app/api/adapters/json_adapter.py
Response adapter for synchronous JSON transport.
"""
from typing import Any, Dict
from app.schemas.api.chat_response import SuccessResponse


class JSONResponseAdapter:
    """
    Adapts the orchestrator's output into a standardized, production-grade JSON response.
    """

    @staticmethod
    def adapt(orchestrator_result: Dict[str, Any], session_id: str) -> SuccessResponse:
        """
        Converts the raw orchestrator dictionary into a SuccessResponse model.
        """
        response_text = orchestrator_result.get("response", "")
        agent_id = orchestrator_result.get("agent") or "pandit-ramesh"
        insights = orchestrator_result.get("insights") or []

        return SuccessResponse(
            message="Response generated.",
            data={
                "response": response_text,
                "agent": agent_id,
                "session_id": session_id,
                "insights": insights,
            }
        )
