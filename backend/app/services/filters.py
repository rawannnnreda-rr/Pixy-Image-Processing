"""Filters: threshold, blurs, sharpen, edge detection."""

import cv2
import numpy as np

from app.errors import InvalidParameterError
from app.imaging.model import ImageData
from app.services.common import (
    apply_interpolating,
    apply_to_color,
    check_int,
    check_number,
    check_odd,
    gray_to_bgr,
)

EDGE_METHODS = ("canny", "sobel", "laplacian")


def _gray(bgr):
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)


def threshold(image: ImageData, value=128) -> ImageData:
    """Pure black & white: pixels brighter than `value` (0..255) become white."""
    value = check_int("value", value, 0, 255)

    def change(bgr):
        _, binary = cv2.threshold(_gray(bgr), value, 255, cv2.THRESH_BINARY)
        return gray_to_bgr(binary)

    return apply_to_color(image, change)


def gaussian_blur(image: ImageData, kernel_size=5) -> ImageData:
    """Smooth blur. kernel_size must be odd (1..99); bigger = blurrier."""
    kernel_size = check_odd("kernel_size", kernel_size, 1, 99)
    if kernel_size == 1:
        return image
    size = (kernel_size, kernel_size)
    return apply_interpolating(image, lambda array: cv2.GaussianBlur(array, size, 0))


def median_blur(image: ImageData, kernel_size=5) -> ImageData:
    """Removes speckle noise while keeping edges. kernel_size must be odd (3..31)."""
    kernel_size = check_odd("kernel_size", kernel_size, 3, 31)
    return apply_to_color(image, lambda bgr: cv2.medianBlur(bgr, kernel_size))


def sharpen(image: ImageData, amount=1.0, radius=1.0) -> ImageData:
    """Unsharp mask: adds `amount` times the difference between the image and its blur."""
    amount = check_number("amount", amount, 0, 5)
    radius = check_number("radius", radius, 0.5, 10)
    if amount == 0:
        return image

    def change(bgr):
        blurred = cv2.GaussianBlur(bgr, (0, 0), sigmaX=float(radius))
        return cv2.addWeighted(bgr, 1.0 + amount, blurred, -amount, 0)  # result is clipped to 0..255

    return apply_to_color(image, change)


def _scaled_to_uint8(magnitude):
    peak = float(magnitude.max()) if magnitude.size else 0.0
    if peak <= 0:
        return np.zeros(magnitude.shape, np.uint8)
    return np.clip(magnitude * (255.0 / peak) + 0.5, 0, 255).astype(np.uint8)


def edges(image: ImageData, method="canny", low=100, high=200) -> ImageData:
    """White edges on a black background. `low`/`high` are only used by 'canny'."""
    if method not in EDGE_METHODS:
        raise InvalidParameterError("method must be 'canny', 'sobel' or 'laplacian'.")
    low = check_int("low", low, 0, 1000)
    high = check_int("high", high, 0, 1000)
    if method == "canny" and low >= high:
        raise InvalidParameterError(f"low ({low}) must be smaller than high ({high}).")

    def change(bgr):
        gray = _gray(bgr)
        if method == "canny":
            result = cv2.Canny(cv2.GaussianBlur(gray, (5, 5), 1.4), low, high)
        elif method == "sobel":
            smooth = cv2.GaussianBlur(gray, (3, 3), 0)
            gx = cv2.Sobel(smooth, cv2.CV_32F, 1, 0, ksize=3)
            gy = cv2.Sobel(smooth, cv2.CV_32F, 0, 1, ksize=3)
            result = _scaled_to_uint8(cv2.magnitude(gx, gy))
        else:
            smooth = cv2.GaussianBlur(gray, (3, 3), 0)
            result = _scaled_to_uint8(np.abs(cv2.Laplacian(smooth, cv2.CV_32F, ksize=3)))
        return gray_to_bgr(result)

    return apply_to_color(image, change)
