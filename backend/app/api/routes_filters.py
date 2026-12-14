"""Threshold, blurs, sharpen, edge detection."""

from typing import Annotated, Literal

from fastapi import APIRouter, Query
from fastapi.responses import Response

from app.api import pipeline
from app.api.deps import IMAGE_RESPONSES, AppSettings, Output, UploadedFile, image_response, read_upload
from app.services import filters

router = APIRouter(prefix="/filters", tags=["Filters"])

EdgeMethod = Literal["canny", "sobel", "laplacian"]


@router.post("/threshold", response_class=Response, response_model=None, responses=IMAGE_RESPONSES, summary="Binary threshold (black & white)")
def threshold_image(
    file: UploadedFile,
    settings: AppSettings,
    out: Output,
    value: Annotated[int, Query(ge=0, le=255, description="Pixels brighter than this become white.")] = 128,
) -> Response:
    data = read_upload(file, settings)
    result = pipeline.process_image(data, lambda image: filters.threshold(image, value), out, settings, name="threshold")
    return image_response(result)


@router.post("/gaussian-blur", response_class=Response, response_model=None, responses=IMAGE_RESPONSES, summary="Gaussian blur")
def gaussian_blur_image(
    file: UploadedFile,
    settings: AppSettings,
    out: Output,
    kernel_size: Annotated[int, Query(ge=1, le=99, description="Odd number, 1-99. Bigger = blurrier.")] = 5,
) -> Response:
    data = read_upload(file, settings)
    result = pipeline.process_image(
        data, lambda image: filters.gaussian_blur(image, kernel_size), out, settings, name="gaussian-blur"
    )
    return image_response(result)


@router.post("/median-blur", response_class=Response, response_model=None, responses=IMAGE_RESPONSES, summary="Median blur (noise removal)")
def median_blur_image(
    file: UploadedFile,
    settings: AppSettings,
    out: Output,
    kernel_size: Annotated[int, Query(ge=3, le=31, description="Odd number, 3-31.")] = 5,
) -> Response:
    data = read_upload(file, settings)
    result = pipeline.process_image(
        data, lambda image: filters.median_blur(image, kernel_size), out, settings, name="median-blur"
    )
    return image_response(result)


@router.post("/sharpen", response_class=Response, response_model=None, responses=IMAGE_RESPONSES, summary="Sharpen (unsharp mask)")
def sharpen_image(
    file: UploadedFile,
    settings: AppSettings,
    out: Output,
    amount: Annotated[float, Query(ge=0, le=5, description="Strength. 0 = no change.")] = 1.0,
    radius: Annotated[float, Query(ge=0.5, le=10, description="Blur radius used to find the details.")] = 1.0,
) -> Response:
    data = read_upload(file, settings)
    result = pipeline.process_image(
        data, lambda image: filters.sharpen(image, amount, radius), out, settings, name="sharpen"
    )
    return image_response(result)


@router.post("/edges", response_class=Response, response_model=None, responses=IMAGE_RESPONSES, summary="Edge detection")
def edge_image(
    file: UploadedFile,
    settings: AppSettings,
    out: Output,
    method: Annotated[EdgeMethod, Query(description="canny, sobel or laplacian.")] = "canny",
    low: Annotated[int, Query(ge=0, le=1000, description="Canny lower threshold.")] = 100,
    high: Annotated[int, Query(ge=0, le=1000, description="Canny upper threshold (must be above low).")] = 200,
) -> Response:
    data = read_upload(file, settings)
    result = pipeline.process_image(
        data, lambda image: filters.edges(image, method, low, high), out, settings, name="edges"
    )
    return image_response(result)
