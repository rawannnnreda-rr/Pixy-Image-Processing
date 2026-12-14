"""
Colour adjustments: brightness, contrast, saturation, grayscale.

Brightness and contrast use a lookup table (LUT): a 256-entry list that says "input
value 0 becomes ..., input value 1 becomes ...". It is fast, and it can never overflow
(plain uint8 arithmetic wraps around: 250 + 20 would become 14, not 255).
"""

import cv2
import numpy as np

from app.imaging.model import ImageData
from app.services.common import apply_to_color, check_number, gray_to_bgr

_LEVELS = np.arange(256, dtype=np.float64)


def _apply_lut(image, lut):
    return apply_to_color(image, lambda bgr: cv2.LUT(bgr, lut))


def _make_lut(values):
    return np.clip(np.floor(values + 0.5), 0, 255).astype(np.uint8)  # round half up


def brightness(image: ImageData, value) -> ImageData:
    """value -100..100. 0 = unchanged, +100 = adds 255 (all white), -100 = all black."""
    value = check_number("value", value, -100, 100)
    if value == 0:
        return image
    return _apply_lut(image, _make_lut(_LEVELS + value * 255 / 100))


def contrast(image: ImageData, value) -> ImageData:
    """value -100..100. 0 = unchanged, -100 = flat grey, +100 = 3x contrast (around mid-grey)."""
    value = check_number("value", value, -100, 100)
    if value == 0:
        return image
    factor = (100 + value) / 100 if value < 0 else 1 + 2 * value / 100
    return _apply_lut(image, _make_lut((_LEVELS - 128) * factor + 128))


def saturation(image: ImageData, value) -> ImageData:
    """value -100..100. 0 = unchanged, -100 = grayscale, +100 = twice as colourful."""
    value = check_number("value", value, -100, 100)
    if value == 0:
        return image
    lut = _make_lut(_LEVELS * (1 + value / 100))

    def change(bgr):
        hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
        hsv[..., 1] = cv2.LUT(np.ascontiguousarray(hsv[..., 1]), lut)
        return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)

    return apply_to_color(image, change)


def grayscale(image: ImageData) -> ImageData:
    return apply_to_color(image, lambda bgr: gray_to_bgr(cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)))


def swap_red_blue(image: ImageData) -> ImageData:
    """Exchanges the red and blue channels (what the old /rgb endpoint did)."""
    return apply_to_color(image, lambda bgr: np.ascontiguousarray(bgr[..., ::-1]))
