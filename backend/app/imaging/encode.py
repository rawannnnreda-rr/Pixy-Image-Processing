"""Turning an ImageData back into PNG or JPEG bytes."""

import cv2
import numpy as np

from app.errors import InvalidParameterError, ProcessingError
from app.imaging.model import ImageData

OUTPUT_TYPES = {
    "png": ("image/png", "png", ".png"),
    "jpeg": ("image/jpeg", "jpeg", ".jpg"),
}


def media_type_for(fmt):
    return OUTPUT_TYPES[fmt][0]


def extension_for(fmt):
    return OUTPUT_TYPES[fmt][2]


def composite_on_white(image: ImageData):
    """JPEG cannot store transparency, so transparent areas are painted white."""
    if image.alpha is None:
        return image.bgr
    alpha = image.alpha[..., None].astype(np.uint16)
    blended = (image.bgr.astype(np.uint16) * alpha + 255 * (255 - alpha) + 127) // 255
    return blended.astype(np.uint8)


def encode_image(image: ImageData, fmt="png", quality=92):
    fmt = fmt.lower()
    if fmt not in OUTPUT_TYPES:
        raise InvalidParameterError(f"Unknown output format {fmt!r}. Use 'png' or 'jpeg'.")
    if not 1 <= int(quality) <= 100:
        raise InvalidParameterError("quality must be between 1 and 100.")

    if fmt == "png":
        pixels = image.bgr
        if image.alpha is not None:
            pixels = np.concatenate([image.bgr, image.alpha[..., None]], axis=2)  # BGRA
        ok, encoded = cv2.imencode(".png", pixels, [cv2.IMWRITE_PNG_COMPRESSION, 3])
    else:
        ok, encoded = cv2.imencode(
            ".jpg", composite_on_white(image), [cv2.IMWRITE_JPEG_QUALITY, int(quality)]
        )

    if not ok:
        raise ProcessingError("The result image could not be encoded.")
    return encoded.tobytes()
