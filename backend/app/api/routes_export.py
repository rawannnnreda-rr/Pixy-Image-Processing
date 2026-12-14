"""Export: convert an image to PNG or JPEG for download."""

from fastapi import APIRouter
from fastapi.responses import Response

from app.api import pipeline
from app.api.deps import IMAGE_RESPONSES, AppSettings, Output, UploadedFile, image_response, read_upload

router = APIRouter(tags=["Export"])


@router.post("/export", response_class=Response, response_model=None, responses=IMAGE_RESPONSES, summary="Convert an image to PNG or JPEG")
def export_image(file: UploadedFile, settings: AppSettings, out: Output) -> Response:
    data = read_upload(file, settings)
    result = pipeline.process_image(data, lambda image: image, out, settings, name="export")
    return image_response(result, disposition="attachment")
