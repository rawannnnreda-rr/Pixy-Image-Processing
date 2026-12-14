"""Small helpers shared by the routes (FastAPI-specific)."""

from typing import Annotated, Literal

from fastapi import Depends, File, Query, UploadFile
from fastapi.responses import Response

from app.api import pipeline
from app.config import Settings, get_settings
from app.imaging.validation import read_limited
from app.schemas import ErrorResponse

OutputFormat = Literal["png", "jpeg"]

# The uploaded image (multipart form field called "file").
UploadedFile = Annotated[UploadFile, File(description="The image to process (PNG, JPEG or WebP).")]

# The settings of the running app (see create_app in main.py).
AppSettings = Annotated[Settings, Depends(get_settings)]


def output_options(
    fmt: Annotated[
        OutputFormat, Query(alias="format", description="Output format: 'png' (default, keeps transparency) or 'jpeg'.")
    ] = "png",
    quality: Annotated[int, Query(ge=1, le=100, description="JPEG quality, 1-100 (ignored for PNG).")] = 92,
) -> pipeline.OutputOptions:
    return pipeline.OutputOptions(format=fmt, quality=quality)


# Every image endpoint accepts ?format=...&quality=...
Output = Annotated[pipeline.OutputOptions, Depends(output_options)]


def read_upload(file: UploadFile, settings: Settings) -> bytes:
    """Read the upload, refusing it as soon as it exceeds the size limit."""
    return read_limited(file.file, settings.max_upload_bytes)


def image_response(result: pipeline.ProcessedImage, disposition="inline") -> Response:
    return Response(
        content=result.content,
        media_type=result.media_type,
        headers=pipeline.response_headers(result, disposition),
    )


# --- documentation of the possible answers (shown in Swagger) -------------

ERROR_RESPONSES = {
    400: {"model": ErrorResponse, "description": "The file is not a valid image."},
    413: {"model": ErrorResponse, "description": "The file or image is too large."},
    415: {"model": ErrorResponse, "description": "Unsupported image format."},
    422: {"model": ErrorResponse, "description": "An option has an invalid value."},
    500: {"model": ErrorResponse, "description": "Unexpected processing error."},
}

IMAGE_RESPONSES = {
    200: {
        "description": "The processed image (headers X-Image-Width / X-Image-Height / X-Image-Has-Alpha).",
        "content": {"image/png": {}, "image/jpeg": {}},
    },
    **ERROR_RESPONSES,
}

JSON_RESPONSES = dict(ERROR_RESPONSES)
