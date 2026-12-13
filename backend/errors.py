"""Unified error responses: {"error": {"code", "message", "request_id"}}."""

import contextvars
import logging
import uuid
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from markitdown import FileConversionException, UnsupportedFormatException
from starlette.exceptions import HTTPException as StarletteHTTPException

log = logging.getLogger("markitdown")

request_id_var: contextvars.ContextVar[str] = contextvars.ContextVar("request_id", default="-")

_STATUS_CODES = {
    400: "BAD_REQUEST",
    404: "NOT_FOUND",
    405: "METHOD_NOT_ALLOWED",
    413: "PAYLOAD_TOO_LARGE",
    422: "VALIDATION_ERROR",
    429: "RATE_LIMITED",
    501: "NOT_IMPLEMENTED",
}


class CodedHTTPException(StarletteHTTPException):
    """HTTP error carrying a stable `code` (and values) that the UI translates."""

    def __init__(
        self, status_code: int, detail: str, code: str, params: dict[str, object] | None = None
    ) -> None:
        super().__init__(status_code=status_code, detail=detail)
        self.code = code
        self.params = params


def error_response(
    status: int,
    code: str,
    message: str,
    headers: dict[str, str] | None = None,
    params: dict[str, object] | None = None,
) -> JSONResponse:
    error: dict[str, object] = {
        "code": code,
        "message": message,
        "request_id": request_id_var.get(),
    }
    if params:
        error["params"] = params
    return JSONResponse(status_code=status, content={"error": error}, headers=headers)


async def request_id_middleware(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    incoming = request.headers.get("x-request-id", "")
    rid = incoming if incoming.isalnum() and len(incoming) <= 64 else uuid.uuid4().hex
    token = request_id_var.set(rid)
    try:
        response = await call_next(request)
    finally:
        request_id_var.reset(token)
    response.headers["X-Request-ID"] = rid
    return response


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(StarletteHTTPException)
    async def http_exc(request: Request, exc: StarletteHTTPException):
        message = exc.detail if isinstance(exc.detail, str) else "Request failed"
        if isinstance(exc, CodedHTTPException):
            return error_response(exc.status_code, exc.code, message, params=exc.params)
        code = _STATUS_CODES.get(exc.status_code, "HTTP_ERROR")
        return error_response(exc.status_code, code, message)

    @app.exception_handler(RequestValidationError)
    async def validation_exc(request: Request, exc: RequestValidationError):
        return error_response(422, "VALIDATION_ERROR", "Invalid request payload")

    @app.exception_handler(UnsupportedFormatException)
    async def unsupported(request: Request, exc: UnsupportedFormatException):
        return error_response(422, "UNSUPPORTED_FORMAT", "Unsupported file format")

    @app.exception_handler(FileConversionException)
    async def conversion(request: Request, exc: FileConversionException):
        log.warning("Conversion error [%s]: %s", request_id_var.get(), exc)
        return error_response(422, "CONVERSION_FAILED", "File could not be converted")

    @app.exception_handler(Exception)
    async def generic(request: Request, exc: Exception):
        log.exception("Unhandled error [%s]", request_id_var.get())
        return error_response(500, "INTERNAL_ERROR", "Internal server error")
