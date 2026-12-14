"""Image information and histogram (JSON answers)."""

from fastapi import APIRouter

from app.api import pipeline
from app.api.deps import JSON_RESPONSES, AppSettings, UploadedFile, read_upload
from app.schemas import HistogramResult, ImageInfo
from app.services import analysis

router = APIRouter(prefix="/analysis", tags=["Analysis"])


@router.post("/info", response_model=ImageInfo, responses=JSON_RESPONSES, summary="Image information")
def image_information(file: UploadedFile, settings: AppSettings) -> dict:
    data = read_upload(file, settings)
    return pipeline.analyze_image(data, analysis.image_info, settings, name="info")


@router.post("/histogram", response_model=HistogramResult, responses=JSON_RESPONSES, summary="Histogram (256 bins per channel)")
def image_histogram(file: UploadedFile, settings: AppSettings) -> dict:
    data = read_upload(file, settings)
    return pipeline.analyze_image(data, analysis.histogram, settings, name="histogram")
