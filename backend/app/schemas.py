"""Shapes of the JSON answers (they also make the Swagger docs accurate)."""

from pydantic import BaseModel


class AverageColor(BaseModel):
    r: int
    g: int
    b: int
    hex: str


class ImageInfo(BaseModel):
    width: int
    height: int
    megapixels: float
    aspect_ratio: float
    format: str | None
    original_mode: str | None
    file_size_bytes: int | None
    has_alpha: bool
    has_transparent_pixels: bool
    average_color: AverageColor
    mean_brightness: float


class HistogramChannels(BaseModel):
    red: list[int]
    green: list[int]
    blue: list[int]
    luminance: list[int]


class HistogramResult(BaseModel):
    bins: int
    pixel_count: int
    channels: HistogramChannels


class HealthResponse(BaseModel):
    status: str
    version: str
    environment: str


class LimitsResponse(BaseModel):
    max_upload_bytes: int
    max_pixels: int
    max_output_side: int
    input_formats: list[str]
    output_formats: list[str]


class ErrorDetail(BaseModel):
    field: str
    message: str


class ErrorResponse(BaseModel):
    detail: str
    code: str
    errors: list[ErrorDetail] | None = None
