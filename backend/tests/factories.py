"""Builds small test pictures in code (no image files are stored in the project)."""

import io
from pathlib import Path

import numpy as np
from PIL import Image

from app.config import Settings
from app.imaging.decode import decode_image
from app.imaging.model import ImageData

BACKEND_DIR = Path(__file__).resolve().parent.parent
SETTINGS = Settings()


def gradient_rgb(width=64, height=48):
    """
    A colourful, ASYMMETRIC picture: red grows to the right, green grows downward,
    a red marker sits top-left and a blue marker bottom-right. Because it is not
    symmetric, a wrong flip or rotation changes it and the tests notice.
    """
    rgb = np.zeros((height, width, 3), np.uint8)
    rgb[..., 0] = np.linspace(0, 255, width, dtype=np.uint8)[None, :]
    rgb[..., 1] = np.linspace(0, 255, height, dtype=np.uint8)[:, None]
    rgb[..., 2] = 128
    rgb[:4, :4] = (255, 0, 0)
    rgb[-4:, -4:] = (0, 0, 255)
    return rgb


def solid_rgb(color, width=10, height=10):
    rgb = np.zeros((height, width, 3), np.uint8)
    rgb[...] = color
    return rgb


def red_square_on_transparent(size=40, inner=(10, 30)):
    """Opaque pure-red square in the middle; everything else fully transparent AND black."""
    rgba = np.zeros((size, size, 4), np.uint8)
    a, b = inner
    rgba[a:b, a:b] = (255, 0, 0, 255)
    return rgba


# ---- bytes of every kind of file ------------------------------------------


def _save(image, fmt, **kwargs):
    buffer = io.BytesIO()
    image.save(buffer, fmt, **kwargs)
    return buffer.getvalue()


def png_bytes(rgb, **kwargs):
    return _save(Image.fromarray(rgb, "RGB"), "PNG", **kwargs)


def rgba_png_bytes(rgba):
    return _save(Image.fromarray(rgba, "RGBA"), "PNG")


def jpeg_bytes(rgb, quality=95, **kwargs):
    return _save(Image.fromarray(rgb, "RGB"), "JPEG", quality=quality, **kwargs)


def webp_bytes(rgb_or_rgba):
    mode = "RGBA" if rgb_or_rgba.shape[2] == 4 else "RGB"
    return _save(Image.fromarray(rgb_or_rgba, mode), "WEBP", lossless=True)


def gray_png_bytes(gray):
    return _save(Image.fromarray(gray, "L"), "PNG")


def gray_alpha_png_bytes(gray, alpha):
    return _save(Image.fromarray(np.stack([gray, alpha], axis=-1), "LA"), "PNG")


def palette_png_transparent_bytes():
    """Left half = palette index 0 (transparent), right half = index 1 (red)."""
    indices = np.zeros((8, 8), np.uint8)
    indices[:, 4:] = 1
    image = Image.fromarray(indices, "P")
    image.putpalette([0, 0, 0, 255, 0, 0] + [0] * (768 - 6))
    return _save(image, "PNG", transparency=0)


def png16_bytes(values):
    import cv2

    ok, encoded = cv2.imencode(".png", np.asarray(values, dtype=np.uint16))
    assert ok
    return encoded.tobytes()


def cmyk_jpeg_bytes():
    return _save(Image.new("CMYK", (16, 16), (0, 0, 0, 0)), "JPEG")


def png_with_orientation_bytes(rgb, orientation):
    exif = Image.Exif()
    exif[0x0112] = orientation
    return _save(Image.fromarray(rgb, "RGB"), "PNG", exif=exif)


def jpeg_with_orientation_bytes(rgb, orientation):
    exif = Image.Exif()
    exif[0x0112] = orientation
    return _save(Image.fromarray(rgb, "RGB"), "JPEG", quality=95, exif=exif)


def gif_bytes():
    return _save(Image.new("P", (8, 8)), "GIF")


def bmp_bytes():
    return _save(Image.new("RGB", (8, 8)), "BMP")


def truncated_png_bytes():
    noise = np.random.default_rng(7).integers(0, 256, (120, 120, 3), dtype=np.uint8)
    data = png_bytes(noise)
    return data[: len(data) // 2]


# ---- ImageData helpers -------------------------------------------------------


def make_image(rgb, alpha=None):
    """ImageData from an RGB array (converted to BGR like the real decoder does)."""
    return ImageData(bgr=np.ascontiguousarray(rgb[..., ::-1]), alpha=alpha)


def make_image_from_rgba(rgba):
    return make_image(rgba[..., :3], np.ascontiguousarray(rgba[..., 3]))


def decode(data, settings=SETTINGS):
    return decode_image(data, settings)
