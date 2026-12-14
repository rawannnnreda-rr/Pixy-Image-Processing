
"""Section 4: Image Cropping, Resizing, Rescaling and Quantization."""

import cv2
import numpy as np

from app.errors import InvalidParameterError
from app.imaging.model import ImageData
from app.services.common import apply_geometry, apply_to_color


def crop_section4(
    image: ImageData,
    x: int,
    y: int,
    width: int,
    height: int,
) -> ImageData:
    """Crop an image using user-defined coordinates."""

    if x < 0 or y < 0 or width < 1 or height < 1:
        raise InvalidParameterError("Invalid crop coordinates or dimensions.")

    if x + width > image.width or y + height > image.height:
        raise InvalidParameterError("Crop area exceeds image boundaries.")

    return apply_geometry(
        image,
        lambda array: np.ascontiguousarray(
            array[y:y + height, x:x + width]
        ),
    )


def resize_section4(
    image: ImageData,
    width: int,
    height: int,
) -> ImageData:
    """Resize an image using user-defined width and height."""

    if width < 1 or height < 1:
        raise InvalidParameterError("Width and height must be positive.")

    resized = cv2.resize(
        image.bgr,
        (width, height),
        interpolation=cv2.INTER_LINEAR,
    )

    alpha = None

    if image.alpha is not None:
        alpha = cv2.resize(
            image.alpha,
            (width, height),
            interpolation=cv2.INTER_LINEAR,
        )

    return image.replace(bgr=resized, alpha=alpha)


def rescale_section4(image: ImageData, scale: float) -> ImageData:
    """Rescale an image by 25%, 50% or 75%."""

    if scale not in (0.25, 0.50, 0.75):
        raise InvalidParameterError("Scale must be 0.25, 0.50 or 0.75.")

    new_width = max(1, round(image.width * scale))
    new_height = max(1, round(image.height * scale))

    resized = cv2.resize(
        image.bgr,
        (new_width, new_height),
        interpolation=cv2.INTER_LINEAR,
    )

    alpha = None

    if image.alpha is not None:
        alpha = cv2.resize(
            image.alpha,
            (new_width, new_height),
            interpolation=cv2.INTER_LINEAR,
        )

    return image.replace(bgr=resized, alpha=alpha)


def quantize_section4(image: ImageData, levels: int) -> ImageData:
    """Quantize image color values."""

    if levels not in (32, 16, 8, 4):
        raise InvalidParameterError("Levels must be 32, 16, 8 or 4.")

    bins = np.linspace(0, 255, levels)
    indices = np.digitize(image.bgr, bins)
    indices = np.clip(indices, 1, len(bins)) - 1

    quantized = bins[indices].astype(np.uint8)

    return apply_to_color(image, lambda _: quantized)
