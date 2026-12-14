"""
The original (version 1) endpoints, kept so that nothing built on them breaks.

They behave exactly as before - fixed settings, PNG answer - but they now share the
new engine, so they also preserve PNG transparency and enforce the upload limits.
New code should use the /api/v1/... endpoints instead.
"""

import cv2
from fastapi import APIRouter
from fastapi.responses import Response

from app.api import pipeline
from app.api.deps import IMAGE_RESPONSES, AppSettings, UploadedFile, image_response, read_upload
from app.services import adjust, filters, transform

router = APIRouter(tags=["Legacy (deprecated)"], deprecated=True)

_PNG = pipeline.OutputOptions()


def _run(file, settings, operation, name):
    data = read_upload(file, settings)
    return image_response(pipeline.process_image(data, operation, _PNG, settings, name=name))


@router.post("/resize", response_class=Response, response_model=None, responses=IMAGE_RESPONSES, summary="Resize to 340x200")
def legacy_resize(file: UploadedFile, settings: AppSettings) -> Response:
    return _run(
        file,
        settings,
        lambda image: transform.resize(image, 340, 200, interpolation=cv2.INTER_LINEAR),
        "legacy-resize",
    )


@router.post("/rotate", response_class=Response, response_model=None, responses=IMAGE_RESPONSES, summary="Rotate 90 degrees counterclockwise")
def legacy_rotate(file: UploadedFile, settings: AppSettings) -> Response:
    return _run(file, settings, lambda image: transform.rotate(image, -90), "legacy-rotate")


@router.post("/grayscale", response_class=Response, response_model=None, responses=IMAGE_RESPONSES, summary="Convert to grayscale")
def legacy_grayscale(file: UploadedFile, settings: AppSettings) -> Response:
    return _run(file, settings, adjust.grayscale, "legacy-grayscale")


@router.post("/threshold", response_class=Response, response_model=None, responses=IMAGE_RESPONSES, summary="Binary threshold at 128")
def legacy_threshold(file: UploadedFile, settings: AppSettings) -> Response:
    return _run(file, settings, lambda image: filters.threshold(image, 128), "legacy-threshold")


@router.post("/rgb", response_class=Response, response_model=None, responses=IMAGE_RESPONSES, summary="Swap the red and blue channels")
def legacy_rgb(file: UploadedFile, settings: AppSettings) -> Response:
    return _run(file, settings, adjust.swap_red_blue, "legacy-rgb")
