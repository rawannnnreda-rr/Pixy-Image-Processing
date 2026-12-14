"""Brightness, contrast, saturation, grayscale."""

from typing import Annotated

from fastapi import APIRouter, Query
from fastapi.responses import Response

from app.api import pipeline
from app.api.deps import IMAGE_RESPONSES, AppSettings, Output, UploadedFile, image_response, read_upload
from app.services import adjust

router = APIRouter(prefix="/adjust", tags=["Adjust"])

Amount = Annotated[int, Query(ge=-100, le=100, description="-100 to 100. 0 = no change.")]


@router.post("/brightness", response_class=Response, response_model=None, responses=IMAGE_RESPONSES, summary="Change brightness")
def brightness_image(file: UploadedFile, settings: AppSettings, out: Output, value: Amount) -> Response:
    data = read_upload(file, settings)
    result = pipeline.process_image(data, lambda image: adjust.brightness(image, value), out, settings, name="brightness")
    return image_response(result)


@router.post("/contrast", response_class=Response, response_model=None, responses=IMAGE_RESPONSES, summary="Change contrast")
def contrast_image(file: UploadedFile, settings: AppSettings, out: Output, value: Amount) -> Response:
    data = read_upload(file, settings)
    result = pipeline.process_image(data, lambda image: adjust.contrast(image, value), out, settings, name="contrast")
    return image_response(result)


@router.post("/saturation", response_class=Response, response_model=None, responses=IMAGE_RESPONSES, summary="Change saturation")
def saturation_image(file: UploadedFile, settings: AppSettings, out: Output, value: Amount) -> Response:
    data = read_upload(file, settings)
    result = pipeline.process_image(data, lambda image: adjust.saturation(image, value), out, settings, name="saturation")
    return image_response(result)


@router.post("/grayscale", response_class=Response, response_model=None, responses=IMAGE_RESPONSES, summary="Convert to grayscale")
def grayscale_image(file: UploadedFile, settings: AppSettings, out: Output) -> Response:
    data = read_upload(file, settings)
    result = pipeline.process_image(data, adjust.grayscale, out, settings, name="grayscale")
    return image_response(result)
