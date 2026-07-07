"""
app/api/error_handlers.py
Centralized error handling architecture for standardized API error responses.
"""
import asyncio
import logging
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.schemas.api.chat_response import ErrorResponse

logger = logging.getLogger("kundali.error_handlers")


class ToolExecutionError(Exception):
    """Exception raised when an astrological computation tool fails."""
    pass


class OrchestratorExecutionError(Exception):
    """Exception raised when core request orchestration fails."""
    pass


def register_error_handlers(app: FastAPI) -> None:
    """
    Registers centralized global exception handlers to intercept and wrap all 
    exceptions in standard, production-safe error response envelopes.
    """

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        """Catches FastAPI request validation failures."""
        errors = exc.errors()
        first_error = errors[0] if errors else {}
        field = " → ".join(str(loc) for loc in first_error.get("loc", []))
        message = f"Validation error on field '{field}': {first_error.get('msg', 'Invalid value')}"
        
        logger.warning(
            "[ErrorHandler] Validation error  path=%s  message=%s", 
            request.url.path, message
        )
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content=ErrorResponse(
                message=message,
                error_code="VALIDATION_ERROR"
            ).model_dump()
        )

    @app.exception_handler(ValidationError)
    async def pydantic_validation_handler(request: Request, exc: ValidationError):
        """Catches direct Pydantic instantiation validation failures."""
        errors = exc.errors()
        first_error = errors[0] if errors else {}
        field = " → ".join(str(loc) for loc in first_error.get("loc", []))
        message = f"Schema validation failed on '{field}': {first_error.get('msg', 'Invalid shape')}"
        
        logger.warning(
            "[ErrorHandler] Schema validation error  path=%s  message=%s", 
            request.url.path, message
        )
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content=ErrorResponse(
                message=message,
                error_code="VALIDATION_ERROR"
            ).model_dump()
        )

    @app.exception_handler(asyncio.TimeoutError)
    @app.exception_handler(TimeoutError)
    async def timeout_exception_handler(request: Request, exc: Exception):
        """Catches request execution or downstream system timeouts."""
        message = "The request timed out. Please try again or optimize query parameters."
        logger.error(
            "[ErrorHandler] Request timeout  path=%s  error=%s", 
            request.url.path, str(exc)
        )
        return JSONResponse(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            content=ErrorResponse(
                message=message,
                error_code="TIMEOUT_ERROR"
            ).model_dump()
        )

    @app.exception_handler(ToolExecutionError)
    async def tool_execution_handler(request: Request, exc: ToolExecutionError):
        """Catches failures during deterministic Swiss Ephemeris computation."""
        message = f"Astrological tool failure: {str(exc)}"
        logger.error(
            "[ErrorHandler] Tool execution error  path=%s  error=%s", 
            request.url.path, str(exc), exc_info=True
        )
        return JSONResponse(
            status_code=status.HTTP_502_BAD_GATEWAY,
            content=ErrorResponse(
                message=message,
                error_code="TOOL_FAILURE"
            ).model_dump()
        )

    @app.exception_handler(OrchestratorExecutionError)
    async def orchestrator_execution_handler(request: Request, exc: OrchestratorExecutionError):
        """Catches logical pipeline orchestration errors."""
        message = f"Orchestrator pipeline failed: {str(exc)}"
        logger.error(
            "[ErrorHandler] Orchestrator error  path=%s  error=%s", 
            request.url.path, str(exc), exc_info=True
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=ErrorResponse(
                message=message,
                error_code="ORCHESTRATOR_FAILURE"
            ).model_dump()
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException):
        """Catches generic FastAPI/Starlette HTTP exceptions and normalizes them."""
        # Check if detail is already a structured dictionary (e.g. error_response format)
        detail = exc.detail
        if isinstance(detail, dict):
            # Already formatted
            return JSONResponse(status_code=exc.status_code, content=detail)
            
        logger.warning(
            "[ErrorHandler] HTTP exception  path=%s  status=%d  message=%s", 
            request.url.path, exc.status_code, str(detail)
        )
        return JSONResponse(
            status_code=exc.status_code,
            content=ErrorResponse(
                message=str(detail),
                error_code=f"HTTP_{exc.status_code}_ERROR"
            ).model_dump()
        )

    @app.exception_handler(Exception)
    async def catch_all_exception_handler(request: Request, exc: Exception):
        """Safety net for any unexpected or unhandled exception. Never exposes server internals."""
        logger.critical(
            "[ErrorHandler] Unhandled exception occurred  path=%s  error=%s", 
            request.url.path, str(exc), exc_info=True
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=ErrorResponse(
                message="An unexpected internal server error occurred. Our engineers are investigating.",
                error_code="INTERNAL_SERVER_ERROR"
            ).model_dump()
        )
