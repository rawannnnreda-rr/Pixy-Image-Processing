"""Geometry: resize, rotate, flip, crop."""

import math

import cv2
import numpy as np

from app.errors import InvalidParameterError
from app.imaging.model import ImageData
from app.services.common import apply_geometry, apply_interpolating, check_int, check_number

DEFAULT_MAX_SIDE = 8000
DEFAULT_MAX_PIXELS = 40_000_000

FLIP_CODES = {"horizontal": 1, "vertical": 0, "both": -1}  # OpenCV flip codes


def _check_output_size(width, height, max_side, max_pixels, what):
    if width > max_side or height > max_side:
        raise InvalidParameterError(
            f"{what} would be {width}x{height}; the longest allowed side is {max_side} pixels."
        )
    if width * height > max_pixels:
        raise InvalidParameterError(
            f"{what} would have {width * height / 1e6:.1f} megapixels; "
            f"the limit is {max_pixels / 1e6:g} megapixels."
        )


def resize(
    image: ImageData,
    width,
    height,
    *,
    keep_aspect=False,
    interpolation=None,
    max_side=DEFAULT_MAX_SIDE,
    max_pixels=DEFAULT_MAX_PIXELS,
) -> ImageData:
    """
    Resize to exactly width x height, or (keep_aspect=True) to the largest size that
    FITS INSIDE width x height without distorting the picture.
    """
    width = check_int("width", width, 1, 1_000_000)
    height = check_int("height", height, 1, 1_000_000)

    if keep_aspect:
        scale = min(width / image.width, height / image.height)
        width = max(1, round(image.width * scale))
        height = max(1, round(image.height * scale))

    _check_output_size(width, height, max_side, max_pixels, "The resized image")
    if (width, height) == (image.width, image.height):
        return image

    if interpolation is None:
        shrinking = width <= image.width and height <= image.height
        interpolation = cv2.INTER_AREA if shrinking else cv2.INTER_CUBIC  # best quality for each case

    size = (width, height)
    return apply_interpolating(image, lambda array: cv2.resize(array, size, interpolation=interpolation))


_RIGHT_ANGLES = {
    90.0: cv2.ROTATE_90_CLOCKWISE,
    180.0: cv2.ROTATE_180,
    270.0: cv2.ROTATE_90_COUNTERCLOCKWISE,
}


def rotate(
    image: ImageData,
    angle,
    *,
    expand=True,
    max_side=DEFAULT_MAX_SIDE,
    max_pixels=DEFAULT_MAX_PIXELS,
) -> ImageData:
    """
    Rotate CLOCKWISE by `angle` degrees (negative = counterclockwise).

    90 / 180 / 270 degrees are exact and lossless (the width and height swap for 90 and
    270). Any other angle gets transparent corners; expand=True makes the canvas big
    enough to keep the whole picture, expand=False keeps the original canvas size.
    """
    angle = float(check_number("angle", angle, -3600, 3600)) % 360.0
    if angle == 0.0:
        return image
    if angle in _RIGHT_ANGLES:
        code = _RIGHT_ANGLES[angle]
        return apply_geometry(image, lambda array: cv2.rotate(array, code))

    height, width = image.bgr.shape[:2]
    # OpenCV counts positive angles counterclockwise; Pixy counts them clockwise.
    matrix = cv2.getRotationMatrix2D(((width - 1) / 2, (height - 1) / 2), -angle, 1.0)

    if expand:
        cos, sin = abs(matrix[0, 0]), abs(matrix[0, 1])
        new_width = max(1, math.ceil(height * sin + width * cos - 1e-6))
        new_height = max(1, math.ceil(height * cos + width * sin - 1e-6))
        matrix[0, 2] += (new_width - 1) / 2 - (width - 1) / 2
        matrix[1, 2] += (new_height - 1) / 2 - (height - 1) / 2
    else:
        new_width, new_height = width, height

    _check_output_size(new_width, new_height, max_side, max_pixels, "The rotated image")

    if image.alpha is None:  # corners need somewhere to be transparent
        image = image.replace(alpha=np.full((height, width), 255, np.uint8))

    size = (new_width, new_height)
    return apply_interpolating(
        image,
        lambda array: cv2.warpAffine(
            array,
            matrix,
            size,
            flags=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=0,
        ),
    )


def flip(image: ImageData, direction) -> ImageData:
    if direction not in FLIP_CODES:
        raise InvalidParameterError("direction must be 'horizontal', 'vertical' or 'both'.")
    code = FLIP_CODES[direction]
    return apply_geometry(image, lambda array: cv2.flip(array, code))


def crop(image: ImageData, x, y, width, height) -> ImageData:
    x = check_int("x", x, 0, 1_000_000)
    y = check_int("y", y, 0, 1_000_000)
    width = check_int("width", width, 1, 1_000_000)
    height = check_int("height", height, 1, 1_000_000)
    if x + width > image.width or y + height > image.height:
        raise InvalidParameterError(
            f"The crop area (x={x}, y={y}, {width}x{height}) does not fit inside the "
            f"{image.width}x{image.height} image."
        )
    return apply_geometry(image, lambda array: np.ascontiguousarray(array[y : y + height, x : x + width]))
