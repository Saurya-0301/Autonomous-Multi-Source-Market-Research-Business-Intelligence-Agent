"""Domain exception hierarchy and structured HTTP error handlers."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.logging import get_logger, request_id_context

logger = get_logger(__name__)


class MarketMindError(Exception):
    """Base application error carrying a stable machine-readable code."""

    status_code: int = 500
    error_code: str = "internal_error"

    def __init__(self, message: str, *, error_code: str | None = None, status_code: int | None = None) -> None:
        super().__init__(message)
        self.message = message
        if error_code is not None:
            self.error_code = error_code
        if status_code is not None:
            self.status_code = status_code


class ConfigurationError(MarketMindError):
    status_code = 409
    error_code = "configuration_error"


class ResourceNotFoundError(MarketMindError):
    status_code = 404
    error_code = "not_found"


class BudgetExceededError(MarketMindError):
    status_code = 429
    error_code = "budget_exceeded"


class ExternalSourceError(MarketMindError):
    status_code = 502
    error_code = "external_source_error"


def register_exception_handlers(app: FastAPI) -> None:
    """Register structured JSON error handlers on the FastAPI application."""

    @app.exception_handler(MarketMindError)
    async def handle_marketmind_error(_: Request, exc: MarketMindError) -> JSONResponse:
        request_id = request_id_context.get("-")
        logger.warning("Domain error [%s]: %s", exc.error_code, exc.message)
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": exc.error_code,
                    "message": exc.message,
                    "request_id": request_id,
                }
            },
        )

