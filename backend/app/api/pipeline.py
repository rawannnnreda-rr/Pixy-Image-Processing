"""
The glue between "bytes in" and "bytes out" - with NO web framework inside.

    upload bytes --decode--> ImageData --operation--> ImageData --encode--> bytes

`run_guarded` is the safety net: any unexpected crash becomes a clean ProcessingError
(and is written to the server log) instead of a confusing browser error.
"""

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass

import cv2

from app.config import Settings
from app.errors import PixyError, ProcessingError
from app.imaging.decode import decode_image
from app.imaging.encode import encode_image, extension_for, media_type_for
from app.imaging.model import ImageData

logger = logging.getLogger("pixy")

EXPOSED_HEADERS = ["Content-Disposition", "X-Image-Width", "X-Image-Height", "X-Image-Has-Alpha"]


@dataclass(frozen=True)
class OutputOptions:
    format: str = "png"
    quality: int = 92


@dataclass(frozen=True)
class ProcessedImage:
    content: bytes
    media_type: str
    extension: str
    width: int
    height: int
    has_alpha: bool


def run_guarded(name, func):
    started = time.perf_counter()
    try:
        result = func()
    except PixyError:
        raise  # an expected, already-friendly error
    except MemoryError:
        logger.error("%s ran out of memory", name)
        raise ProcessingError("The server ran out of memory. Try a smaller image.") from None
    except cv2.error:
        logger.exception("%s: OpenCV error", name)
        raise ProcessingError() from None
    except Exception:
        logger.exception("%s: unexpected error", name)
        raise ProcessingError() from None
    logger.info("%s finished in %.0f ms", name, (time.perf_counter() - started) * 1000)
    return result


def process_image(
    data: bytes,
    operation: Callable[[ImageData], ImageData],
    options: OutputOptions,
    settings: Settings,
    *,
    name: str,
) -> ProcessedImage:
    def work():
        result = operation(decode_image(data, settings))
        content = encode_image(result, options.format, options.quality)
        return ProcessedImage(
            content=content,
            media_type=media_type_for(options.format),
            extension=extension_for(options.format),
            width=result.width,
            height=result.height,
            has_alpha=result.has_alpha and options.format == "png",  # JPEG cannot keep transparency
        )

    return run_guarded(name, work)


def analyze_image(data: bytes, analyzer: Callable[[ImageData], dict], settings: Settings, *, name: str) -> dict:
    return run_guarded(name, lambda: analyzer(decode_image(data, settings)))


def response_headers(result: ProcessedImage, disposition="inline") -> dict:
    return {
        "X-Image-Width": str(result.width),
        "X-Image-Height": str(result.height),
        "X-Image-Has-Alpha": "true" if result.has_alpha else "false",
        "Content-Disposition": f'{disposition}; filename="pixy-result{result.extension}"',
        "Cache-Control": "no-store",
    }
