# ---------- Section 4 endpoints ----------

from app.services import section4


@router.post("/section4/crop", response_class=Response, response_model=None, responses=IMAGE_RESPONSES)
def section4_crop(
    file: UploadedFile,
    settings: AppSettings,
    out: Output,
    x: Annotated[int, Query(ge=0, description="Left position.")],
    y: Annotated[int, Query(ge=0, description="Top position.")],
    width: Annotated[int, Query(ge=1, description="Crop width.")],
    height: Annotated[int, Query(ge=1, description="Crop height.")],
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