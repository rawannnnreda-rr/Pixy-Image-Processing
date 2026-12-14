"""Image analysis: information and histogram. Transparent pixels are ignored."""

import cv2
import numpy as np

from app.imaging.model import ImageData


def _visible_mask(image: ImageData):
    """A uint8 mask (255 = counts) or None when every pixel counts."""
    if image.alpha is None:
        return None
    return np.where(image.alpha > 0, 255, 0).astype(np.uint8)


def image_info(image: ImageData) -> dict:
    mask = _visible_mask(image)
    visible = int(np.count_nonzero(mask)) if mask is not None else image.width * image.height

    if visible == 0:
        red = green = blue = 0
        brightness = 0.0
    else:
        mean_b, mean_g, mean_r, _ = cv2.mean(image.bgr, mask=mask)
        red, green, blue = (int(round(v)) for v in (mean_r, mean_g, mean_b))
        brightness = float(cv2.mean(cv2.cvtColor(image.bgr, cv2.COLOR_BGR2GRAY), mask=mask)[0])

    return {
        "width": image.width,
        "height": image.height,
        "megapixels": round(image.width * image.height / 1e6, 3),
        "aspect_ratio": round(image.width / image.height, 4),
        "format": image.source.format,
        "original_mode": image.source.mode,
        "file_size_bytes": image.source.file_size,
        "has_alpha": image.has_alpha,
        "has_transparent_pixels": bool(image.alpha is not None and image.alpha.min() < 255),
        "average_color": {"r": red, "g": green, "b": blue, "hex": f"#{red:02x}{green:02x}{blue:02x}"},
        "mean_brightness": round(brightness, 2),
    }


def histogram(image: ImageData) -> dict:
    """256 counts per channel (0 = darkest, 255 = brightest) over the visible pixels."""
    mask = None if image.alpha is None else image.alpha > 0
    gray = cv2.cvtColor(image.bgr, cv2.COLOR_BGR2GRAY)

    def counts(channel):
        values = channel if mask is None else channel[mask]
        return np.bincount(values.ravel(), minlength=256).tolist()

    pixel_count = image.width * image.height if mask is None else int(np.count_nonzero(mask))
    return {
        "bins": 256,
        "pixel_count": pixel_count,
        "channels": {
            "red": counts(image.bgr[..., 2]),
            "green": counts(image.bgr[..., 1]),
            "blue": counts(image.bgr[..., 0]),
            "luminance": counts(gray),
        },
    }
