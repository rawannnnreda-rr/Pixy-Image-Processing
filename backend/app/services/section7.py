"""Section 7: Wavelet Transform."""

import cv2
import numpy as np
import pywt

from app.imaging.model import ImageData


def normalize_for_display(array: np.ndarray) -> np.ndarray:
    """Normalize wavelet coefficients for grayscale display."""

    array = np.asarray(array, dtype=np.float64)

    minimum = np.min(array)
    maximum = np.max(array)

    if maximum == minimum:
        return np.zeros(array.shape, dtype=np.uint8)

    normalized = (array - minimum) / (maximum - minimum)

    return (normalized * 255).clip(0, 255).astype(np.uint8)


def create_wavelet_preview(
    cA: np.ndarray,
    cH: np.ndarray,
    cV: np.ndarray,
    cD: np.ndarray,
    reconstructed: np.ndarray,
    original_shape: tuple[int, int],
) -> np.ndarray:
    """Create a preview containing the four subbands and reconstruction."""

    height, width = original_shape

    arrays = [cA, cH, cV, cD, reconstructed]
    tiles = []

    for array in arrays:
        display = normalize_for_display(array)

        display = cv2.resize(
            display,
            (width, height),
            interpolation=cv2.INTER_LINEAR,
        )

        tiles.append(display)

    blank = np.zeros((height, width), dtype=np.uint8)

    top_row = np.hstack((tiles[0], tiles[1], tiles[2]))
    bottom_row = np.hstack((tiles[3], tiles[4], blank))

    preview = np.vstack((top_row, bottom_row))

    return cv2.cvtColor(preview, cv2.COLOR_GRAY2BGR)


def wavelet_dwt_section7(image: ImageData) -> ImageData:
    """Apply 2D DWT using db5 and reconstruct the image."""

    gray = cv2.cvtColor(image.bgr, cv2.COLOR_BGR2GRAY)

    c = pywt.dwt2(gray, "db5")

    cA = c[0]
    cH, cV, cD = c[1]

    image_rec = pywt.idwt2(c, "db5")
    image_rec = image_rec[:gray.shape[0], :gray.shape[1]]

    preview = create_wavelet_preview(
        cA, cH, cV, cD, image_rec, gray.shape
    )

    return image.replace(bgr=preview)


def wavelet_multilevel_section7(image: ImageData) -> ImageData:
    """Apply Multi-Level 2D Wavelet Decomposition at level 3."""

    gray = cv2.cvtColor(image.bgr, cv2.COLOR_BGR2GRAY)

    c = pywt.wavedec2(gray, "db5", level=3)

    cA = c[0]
    cH, cV, cD = c[1]

    image_rec = pywt.waverec2(c, "db5")
    image_rec = image_rec[:gray.shape[0], :gray.shape[1]]

    preview = create_wavelet_preview(
        cA, cH, cV, cD, image_rec, gray.shape
    )

    return image.replace(bgr=preview)