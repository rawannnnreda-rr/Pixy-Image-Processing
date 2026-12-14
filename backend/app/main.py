"""
Pixy API - application factory
==============================

Start the server (from the backend folder):

    uvicorn main:app --reload              (the old command still works)
    uvicorn app.main:app --reload          (same thing, direct)

This file only WIRES things together; it contains no image logic.
"""

from fastapi import FastAPI
from starlette.middleware.body_limit import RequestBodyLimitMiddleware
from starlette.middleware.cors import CORSMiddleware

from app import __version__
from app.api import pipeline, routes_adjust, routes_analysis, routes_export, routes_filters, routes_legacy
from app.api import routes_system, routes_transform
from app.api.handlers import register_error_handlers
from app.config import Settings, get_settings

API_PREFIX = "/api/v1"
MULTIPART_OVERHEAD_BYTES = 1024 * 1024  # a multipart body is slightly bigger than the file inside it

DESCRIPTION = """
Pixy image-processing API. Upload an image (PNG, JPEG or WebP) to any endpoint and get
the processed image back. PNG transparency is preserved.

* Options go in the **query string**; the image goes in the form field **file**.
* Every image endpoint also accepts `format` (`png` or `jpeg`) and `quality` (1-100).
* Errors are always JSON: `{"detail": "...", "code": "..."}`.
"""


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()

    app = FastAPI(title="Pixy API", version=__version__, description=DESCRIPTION)
    app.state.settings = settings
    # Every route asks for get_settings(); this makes them receive THIS app's settings.
    app.dependency_overrides[get_settings] = lambda: settings

    # Middleware: the LAST one added is the OUTERMOST. CORS must be outermost so that
    # even error answers (like "too large") carry the CORS headers - otherwise the
    # browser hides the real message behind a confusing "CORS error".
    app.add_middleware(RequestBodyLimitMiddleware, max_body_size=settings.max_upload_bytes + MULTIPART_OVERHEAD_BYTES)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "Accept"],
        expose_headers=pipeline.EXPOSED_HEADERS,
        max_age=600,
    )

    register_error_handlers(app)

    app.include_router(routes_system.root_router)
    for router in (
        routes_system.router,
        routes_transform.router,
        routes_adjust.router,
        routes_filters.router,
        routes_analysis.router,
        routes_export.router,
    ):
        app.include_router(router, prefix=API_PREFIX)
    app.include_router(routes_legacy.router)  # old endpoints: /resize, /rotate, ...

    return app


app = create_app()
