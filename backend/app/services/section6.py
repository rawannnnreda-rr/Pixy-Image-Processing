"""Section 6: DCT Transformation."""

import cv2
import numpy as np
import scipy.fftpack

from app.imaging.model import ImageData


def dct_2d(arr: np.ndarray) -> np.ndarray:
    """Apply 2D Discrete Cosine Transform."""
    dct = scipy.fftpack.dct(arr, axis=0, norm="ortho")
    return scipy.fftpack.dct(dct, axis=1, norm="ortho")


def idct_2d(arr: np.ndarray) -> np.ndarray:
    """Apply 2D Inverse Discrete Cosine Transform."""
    idct = scipy.fftpack.idct(arr, axis=0, norm="ortho")
    return scipy.fftpack.idct(idct, axis=1, norm="ortho")


def dct_compress_section6(image: ImageData) -> ImageData:
    """Apply block-based DCT, threshold coefficients, and reconstruct."""

    # Read the image as grayscale, as in the notebook.
    gray = cv2.cvtColor(image.bgr, cv2.COLOR_BGR2GRAY).astype(np.float64)

    img_size = gray.shape
    dct_result = np.zeros(img_size, dtype=np.float64)

    # Apply DCT to 8x8 blocks.
    for i in range(0, img_size[0], 8):
        for j in range(0, img_size[1], 8):
            block = gray[i:i + 8, j:j + 8]
            dct_result[i:i + 8, j:j + 8] = dct_2d(block)

    # Threshold DCT coefficients using the notebook value.
    dct_max = np.max(dct_result)
    thresh = 0.012
    dct_thresh = dct_result * (np.abs(dct_result) > thresh * dct_max)

    # Reconstruct the image using inverse DCT.
    img_dict = np.zeros(img_size, dtype=np.float64)

    for i in range(0, img_size[0], 8):
        for j in range(0, img_size[1], 8):
            block = dct_thresh[i:i + 8, j:j + 8]
            img_dict[i:i + 8, j:j + 8] = idct_2d(block)

    # Convert reconstructed grayscale image to BGR for Pixy's pipeline.
    reconstructed = np.clip(img_dict, 0, 255).astype(np.uint8)
    output_bgr = cv2.cvtColor(reconstructed, cv2.COLOR_GRAY2BGR)

    return image.replace(bgr=output_bgr)
