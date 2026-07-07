"""
app/api/responses.py — Standardized API response helpers.

All endpoints MUST return these formats.
Never return raw dicts from routes.
"""

from typing import Any, Dict


def success_response(data: Any = None, message: str = "Success") -> Dict[str, Any]:
    """
    Standard success envelope.

    Shape:
        {
          "status":  "success",
          "message": "...",
          "data":    { ... }
        }
    """
    return {
        "status":  "success",
        "message": message,
        "data":    data or {},
    }


def error_response(message: str, error_code: str) -> Dict[str, Any]:
    """
    Standard error envelope.

    Shape:
        {
          "status":     "error",
          "message":    "...",
          "error_code": "..."
        }
    """
    return {
        "status":  "error",
        "message": message,
        "error_code": error_code,
    }
