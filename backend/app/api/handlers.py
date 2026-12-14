"""Turns every kind of error into the same JSON shape: {"detail": ..., "code": ...}."""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.errors import PixyError, error_payload

logger = logging.getLogger("pixy")

_HTTP_CODES = {404: "not_found", 405: "method_not_allowed", 413: "file_too_large"}
_LOCATION_PARTS = ("query", "body", "path", "header")


async def pixy_error_handler(request: Request, exc: PixyError):
    return JSONResponse(status_code=exc.status_code, content=error_payload(exc))


async def validation_error_handler(request: Request, exc: RequestValidationError):
    problems = []
    for item in exc.errors():
        parts = [str(part) for part in item.get("loc", ()) if part not in _LOCATION_PARTS]
        problems.append({"field": ".".join(parts) or "request", "message": str(item.get("msg", "Invalid value"))})
    summary = "; ".join(f"{p['field']}: {p['message']}" for p in problems) or "Invalid request."
    return JSONResponse(
        status_code=422,
        content={"detail": f"Invalid request - {summary}", "code": "invalid_parameter", "errors": problems},
    )


async def http_error_handler(request: Request, exc: StarletteHTTPException):
    detail = "The upload is too large." if exc.status_code == 413 else str(exc.detail)
    code = _HTTP_CODES.get(exc.status_code, "http_error")
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": detail, "code": code},
        headers=getattr(exc, "headers", None),
    )


async def unexpected_error_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Something went wrong on the server.", "code": "processing_failed"},
    )


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(PixyError, pixy_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(StarletteHTTPException, http_error_handler)
    app.add_exception_handler(Exception, unexpected_error_handler)
