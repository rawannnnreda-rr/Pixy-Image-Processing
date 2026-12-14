"""Resize, rotate, flip, crop."""

from typing import Annotated, Literal

from fastapi import APIRouter, Query
from fastapi.responses import Response

from app.api import pipeline
from app.api.deps import (
    IMAGE_RESPONSES,
    AppSettings,
    Output,
    UploadedFile,
    image_response,
    read_upload,
)
from app.services import transform, section3, section4, section5, section6, section7

router = APIRouter(prefix="/transform", tags=["Transform"])

FlipDirection = Literal["horizontal", "vertical", "both"]


# ---------- Existing Transform endpoints ----------

@router.post("/rotate", response_class=Response, response_model=None, responses=IMAGE_RESPONSES, summary="Rotate an image")
def rotate_image(
    file: UploadedFile,
    settings: AppSettings,
    out: Output,
    angle: Annotated[float, Query(ge=-3600, le=3600, description="Degrees, CLOCKWISE (negative = counterclockwise).")],
    expand: Annotated[bool, Query(description="true = enlarge the canvas so nothing is cut off.")] = True,
) -> Response:
    data = read_upload(file, settings)
    result = pipeline.process_image(
        data,
        lambda image: transform.rotate(
            image,
            angle,
            expand=expand,
            max_side=settings.max_output_side,
            max_pixels=settings.max_pixels,
        ),
        out,
        settings,
        name="rotate",
    )
    return image_response(result)


@router.post("/flip", response_class=Response, response_model=None, responses=IMAGE_RESPONSES, summary="Flip an image")
def flip_image(
    file: UploadedFile,
    settings: AppSettings,
    out: Output,
    direction: Annotated[FlipDirection, Query(description="horizontal (mirror), vertical or both.")],
) -> Response:
    data = read_upload(file, settings)
    result = pipeline.process_image(
        data,
        lambda image: transform.flip(image, direction),
        out,
        settings,
        name="flip",
    )
    return image_response(result)


@router.post("/crop", response_class=Response, response_model=None, responses=IMAGE_RESPONSES, summary="Crop an image")
def crop_image(
    file: UploadedFile,
    settings: AppSettings,
    out: Output,
    x: Annotated[int, Query(ge=0, le=1_000_000, description="Left edge of the crop area, in pixels.")],
    y: Annotated[int, Query(ge=0, le=1_000_000, description="Top edge of the crop area, in pixels.")],
    width: Annotated[int, Query(ge=1, le=1_000_000, description="Width of the crop area.")],
    height: Annotated[int, Query(ge=1, le=1_000_000, description="Height of the crop area.")],
) -> Response:
    data = read_upload(file, settings)
    result = pipeline.process_image(
        data,
        lambda image: transform.crop(image, x, y, width, height),
        out,
        settings,
        name="crop",
    )
    return image_response(result)


# ---------- Section 3 endpoints ----------

@router.post("/section3/rgb", response_class=Response, response_model=None, responses=IMAGE_RESPONSES)
def section3_rgb(file: UploadedFile, settings: AppSettings, out: Output) -> Response:
    data = read_upload(file, settings)
    result = pipeline.process_image(
        data,
        section3.bgr_to_rgb_section3,
        out,
        settings,
        name="section3-rgb",
    )
    return image_response(result)


@router.post("/section3/resize", response_class=Response, response_model=None, responses=IMAGE_RESPONSES)
def section3_resize(
    file: UploadedFile,
    settings: AppSettings,
    out: Output,
    width: Annotated[int, Query(ge=1, le=100_000, description="Target width in pixels.")],
    height: Annotated[int, Query(ge=1, le=100_000, description="Target height in pixels.")],
) -> Response:
    data = read_upload(file, settings)
    result = pipeline.process_image(
        data,
        lambda image: section3.resize_section3(image, width, height),
        out,
        settings,
        name="section3-resize",
    )
    return image_response(result)


@router.post("/section3/rotate", response_class=Response, response_model=None, responses=IMAGE_RESPONSES)
def section3_rotate(file: UploadedFile, settings: AppSettings, out: Output) -> Response:
    data = read_upload(file, settings)
    result = pipeline.process_image(
        data,
        section3.rotate_section3,
        out,
        settings,
        name="section3-rotate",
    )
    return image_response(result)


@router.post("/section3/grayscale", response_class=Response, response_model=None, responses=IMAGE_RESPONSES)
def section3_grayscale(file: UploadedFile, settings: AppSettings, out: Output) -> Response:
    data = read_upload(file, settings)
    result = pipeline.process_image(
        data,
        section3.grayscale_section3,
        out,
        settings,
        name="section3-grayscale",
    )
    return image_response(result)


@router.post("/section3/binary", response_class=Response, response_model=None, responses=IMAGE_RESPONSES)
def section3_binary(file: UploadedFile, settings: AppSettings, out: Output) -> Response:
    data = read_upload(file, settings)
    result = pipeline.process_image(
        data,
        section3.binary_section3,
        out,
        settings,
        name="section3-binary",
    )
    return image_response(result)


# ---------- Section 4 endpoints ----------

@router.post("/section4/crop", response_class=Response, response_model=None, responses=IMAGE_RESPONSES)
def section4_crop(
    file: UploadedFile,
    settings: AppSettings,
    out: Output,
    x: Annotated[int, Query(ge=0)],
    y: Annotated[int, Query(ge=0)],
    width: Annotated[int, Query(ge=1)],
    height: Annotated[int, Query(ge=1)],
) -> Response:
    data = read_upload(file, settings)
    result = pipeline.process_image(
        data,
        lambda image: section4.crop_section4(image, x, y, width, height),
        out,
        settings,
        name="section4-crop",
    )
    return image_response(result)


@router.post("/section4/resize", response_class=Response, response_model=None, responses=IMAGE_RESPONSES)
def section4_resize(
    file: UploadedFile,
    settings: AppSettings,
    out: Output,
    width: Annotated[int, Query(ge=1, le=100_000)],
    height: Annotated[int, Query(ge=1, le=100_000)],
) -> Response:
    data = read_upload(file, settings)
    result = pipeline.process_image(
        data,
        lambda image: section4.resize_section4(image, width, height),
        out,
        settings,
        name="section4-resize",
    )
    return image_response(result)


@router.post("/section4/rescale", response_class=Response, response_model=None, responses=IMAGE_RESPONSES)
def section4_rescale(
    file: UploadedFile,
    settings: AppSettings,
    out: Output,
    scale: Annotated[float, Query(description="Scale: 0.25, 0.50 or 0.75.")],
) -> Response:
    data = read_upload(file, settings)
    result = pipeline.process_image(
        data,
        lambda image: section4.rescale_section4(image, scale),
        out,
        settings,
        name="section4-rescale",
    )
    return image_response(result)


@router.post("/section4/quantize", response_class=Response, response_model=None, responses=IMAGE_RESPONSES)
def section4_quantize(
    file: UploadedFile,
    settings: AppSettings,
    out: Output,
    levels: Annotated[int, Query(description="Quantization levels: 32, 16, 8 or 4.")],
) -> Response:
    data = read_upload(file, settings)
    result = pipeline.process_image(
        data,
        lambda image: section4.quantize_section4(image, levels),
        out,
        settings,
        name="section4-quantize",
    )
    return image_response(result)


# ---------- Section 5 endpoints ----------

@router.post("/section5/cmy", response_class=Response, response_model=None, responses=IMAGE_RESPONSES)
def section5_cmy(file: UploadedFile, settings: AppSettings, out: Output) -> Response:
    data = read_upload(file, settings)
    result = pipeline.process_image(
        data,
        section5.bgr_to_cmy_section5,
        out,
        settings,
        name="section5-cmy",
    )
    return image_response(result)


@router.post("/section5/cmyk", response_class=Response, response_model=None, responses=IMAGE_RESPONSES)
def section5_cmyk(file: UploadedFile, settings: AppSettings, out: Output) -> Response:
    data = read_upload(file, settings)
    result = pipeline.process_image(
        data,
        section5.bgr_to_cmyk_section5,
        out,
        settings,
        name="section5-cmyk",
    )
    return image_response(result)


@router.post("/section5/hsv", response_class=Response, response_model=None, responses=IMAGE_RESPONSES)
def section5_hsv(file: UploadedFile, settings: AppSettings, out: Output) -> Response:
    data = read_upload(file, settings)
    result = pipeline.process_image(
        data,
        section5.bgr_to_hsv_section5,
        out,
        settings,
        name="section5-hsv",
    )
    return image_response(result)

# ---------- Section 6 endpoints ----------

@router.post("/section6/dct", response_class=Response, response_model=None, responses=IMAGE_RESPONSES)
def section6_dct(file: UploadedFile, settings: AppSettings, out: Output) -> Response:
    data = read_upload(file, settings)
    result = pipeline.process_image(
        data,
        section6.dct_compress_section6,
        out,
        settings,
        name="section6-dct",
    )
    return image_response(result)


# ---------- Section 7: Wavelet Transform endpoints ----------

@router.post(
    "/section7/dwt",
    response_class=Response,
    response_model=None,
    responses=IMAGE_RESPONSES,
)
def section7_dwt(file: UploadedFile, settings: AppSettings, out: Output) -> Response:
    data = read_upload(file, settings)
    result = pipeline.process_image(
        data,
        section7.wavelet_dwt_section7,
        out,
        settings,
        name="section7-dwt",
    )
    return image_response(result)


@router.post(
    "/section7/multilevel",
    response_class=Response,
    response_model=None,
    responses=IMAGE_RESPONSES,
)
def section7_multilevel(file: UploadedFile, settings: AppSettings, out: Output) -> Response:
    data = read_upload(file, settings)
    result = pipeline.process_image(
        data,
        section7.wavelet_multilevel_section7,
        out,
        settings,
        name="section7-multilevel",
    )
    return image_response(result)

