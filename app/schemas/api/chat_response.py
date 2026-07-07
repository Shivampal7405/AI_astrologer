"""
app/schemas/api/chat_response.py
Standardized API response models for successful and error outcomes.
"""
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field


class SuccessResponse(BaseModel):
    """
    Standardized success envelope for all API responses.
    """
    status: str = Field(default="success", description="Indicates the request was successful.")
    message: str = Field(..., description="User-friendly descriptive message of the outcome.")
    data: Dict[str, Any] = Field(default_factory=dict, description="Payload data returned by the endpoint.")

    model_config = {
        "json_schema_extra": {
            "example": {
                "status": "success",
                "message": "Response generated.",
                "data": {
                    "response": "Your career is looking exceptionally bright under Jupiter's aspect.",
                    "agent": "dr-priya",
                    "session_id": "session_123"
                }
            }
        }
    }


class ErrorResponse(BaseModel):
    """
    Standardized error envelope for API error responses.
    """
    status: str = Field(default="error", description="Indicates an error occurred.")
    message: str = Field(..., description="Human-readable description of the error.")
    error_code: str = Field(..., description="Developer-friendly string code classifying the error.")

    model_config = {
        "json_schema_extra": {
            "example": {
                "status": "error",
                "message": "Birth details (DOB, TOB, place) are required before analysis.",
                "error_code": "MISSING_BIRTH_DETAILS"
            }
        }
    }
