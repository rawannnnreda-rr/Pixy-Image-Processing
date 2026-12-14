"""Health, limits and the legacy home page."""

from fastapi import APIRouter

from app import __version__
from app.api.deps import AppSettings
from app.config import INPUT_FORMATS, OUTPUT_FORMATS
from app.schemas import HealthResponse, LimitsResponse

router = APIRouter(tags=["System"])

# GET / (no /api/v1 prefix) - the old "is it running?" message, kept for compatibility.
root_router = APIRouter(tags=["System"])


@root_router.get("/", summary="Is the API running? (legacy home page)")
def home():
    return {"message": "Multimedia Image Processing API is running!"}


@router.get("/health", response_model=HealthResponse, summary="Health check")
def health(settings: AppSettings) -> HealthResponse:
    return HealthResponse(status="ok", version=__version__, environment=settings.environment)


@router.get("/limits", response_model=LimitsResponse, summary="Upload and size limits")
def limits(settings: AppSettings) -> LimitsResponse:
    return LimitsResponse(
        max_upload_bytes=settings.max_upload_bytes,
        max_pixels=settings.max_pixels,
        max_output_side=settings.max_output_side,
        input_formats=list(INPUT_FORMATS),
        output_formats=list(OUTPUT_FORMATS),
    )
