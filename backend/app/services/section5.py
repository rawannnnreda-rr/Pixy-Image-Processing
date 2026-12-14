"""Section 5: Color Space Conversion (CMY, CMYK and HSV)."""

import cv2
import numpy as np

from app.imaging.model import ImageData


def bgr_to_cmy_section5(image: ImageData) -> ImageData:
    """Convert BGR image to CMY using the lecture equations."""
    normalized = image.bgr.astype(np.float32) / 255.0

    b, g, r = cv2.split(normalized)

    c = 1 - r
    m = 1 - g
    y = 1 - b

    cmy_image = cv2.merge([c, m, y])
    cmy_image = (cmy_image * 255).astype(np.uint8)

    # Store channels in BGR order for Pixy's image pipeline.
    output_bgr = np.ascontiguousarray(cmy_image[:, :, ::-1])

    return image.replace(bgr=output_bgr)


def bgr_to_cmyk_section5(image: ImageData) -> ImageData:
    """Convert BGR image to CMYK using the lecture equations."""
    rgb_image = cv2.cvtColor(image.bgr, cv2.COLOR_BGR2RGB)
    rgb_image = rgb_image.astype(np.float32) / 255.0

    r, g, b = cv2.split(rgb_image)

    k = 1 - np.maximum(np.maximum(r, g), b)

    c = (1 - r - k) / (1 - k + 1e-10)
    m = (1 - g - k) / (1 - k + 1e-10)
    y = (1 - b - k) / (1 - k + 1e-10)

    cmyk_image = cv2.merge([c, m, y, k])
    cmyk_image = np.clip(cmyk_image * 255, 0, 255).astype(np.uint8)

    # Pixy stores three color channels plus one alpha channel.
    output_bgr = np.ascontiguousarray(cmyk_image[:, :, :3][:, :, ::-1])
    output_alpha = np.ascontiguousarray(cmyk_image[:, :, 3])

    return image.replace(bgr=output_bgr, alpha=output_alpha)


def bgr_to_hsv_section5(image: ImageData) -> ImageData:
    """Convert BGR image to HSV using OpenCV."""
    hsv_image = cv2.cvtColor(image.bgr, cv2.COLOR_BGR2HSV)

    # Preserve the HSV channel display used in the lecture.
    output_bgr = np.ascontiguousarray(hsv_image[:, :, ::-1])

    return image.replace(bgr=output_bgr)
