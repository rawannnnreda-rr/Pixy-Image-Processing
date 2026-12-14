"""
Turning uploaded bytes into an ImageData.

Pillow is the "front door": it checks the REAL file type (not the file name),
reads the size before loading pixels, understands palette / gray / 16-bit / CMYK
images and phone-photo rotation (EXIF). After that, everything is converted to the
simple BGR + alpha layout described in model.py. THIS is the only place where
RGB is converted to BGR.
"""

import io
import warnings

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from app.config import Settings
from app.errors import ImageTooLargeError, InvalidImageError, UnsupportedFormatError
from app.imaging import validation
from app.imaging.model import ImageData, SourceInfo

EXIF_ORIENTATION_TAG = 0x0112

# Pillow format names we accept. MPO is a JPEG variant that many phones produce.
_FORMAT_ALIASES = {"PNG": "PNG", "JPEG": "JPEG", "MPO": "JPEG", "WEBP": "WEBP"}


def decode_image(data, settings: Settings) -> ImageData:
    validation.ensure_not_empty(data)
    validation.ensure_upload_size(data, settings.max_upload_bytes)

    try:
        with warnings.catch_warnings():
            # Pillow only *warns* for large-ish images; we want that to be an error.
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            image = Image.open(io.BytesIO(data))
    except (Image.DecompressionBombError, Image.DecompressionBombWarning):
        raise ImageTooLargeError() from None
    except UnidentifiedImageError:
        raise InvalidImageError(
            "Invalid image: this file is not a picture (or it is corrupted)."
        ) from None
    except (OSError, ValueError, SyntaxError):
        raise InvalidImageError("Invalid image: the file is damaged and cannot be opened.") from None

    try:
        detected = _FORMAT_ALIASES.get(image.format or "")
        if detected is None:
            raise UnsupportedFormatError(
                f"Unsupported image format ({image.format or 'unknown'}). Please use PNG, JPEG or WebP."
            )

        # The size is known from the file header: refuse huge images BEFORE loading them.
        validation.ensure_pixel_limit(image.width, image.height, settings.max_pixels)

        try:
            image.load()  # first frame only (animations are flattened to their first frame)
        except (OSError, ValueError, SyntaxError):
            raise InvalidImageError(
                "Invalid image: the file is incomplete or corrupted."
            ) from None

        source = SourceInfo(format=detected, mode=image.mode, file_size=len(data))
        image = _apply_exif_orientation(image)
        rgb, alpha = _pillow_to_rgb_alpha(image)
    finally:
        image.close()

    bgr = np.ascontiguousarray(rgb[..., ::-1])  # RGB -> BGR (the one and only place)
    return ImageData(bgr=bgr, alpha=alpha, source=source)


def _apply_exif_orientation(image):
    """Phone photos store 'rotate me' in EXIF; apply it so the picture is upright."""
    try:
        orientation = image.getexif().get(EXIF_ORIENTATION_TAG, 1)
        if orientation in (2, 3, 4, 5, 6, 7, 8):
            return ImageOps.exif_transpose(image)
    except Exception:  # broken EXIF data must never break an upload
        pass
    return image


def _pillow_to_rgb_alpha(image):
    """Return (rgb uint8 HxWx3, alpha uint8 HxW or None) for any Pillow image mode."""
    mode = image.mode

    if mode.startswith("I") or mode == "F":  # 16/32-bit grayscale
        array = np.asarray(image)
        if array.dtype.kind == "f":
            array = np.clip(array, 0, 65535)
        array = np.clip(array.astype(np.int64), 0, 65535)
        if array.max(initial=0) > 255:  # genuine 16-bit data: scale 0..65535 -> 0..255
            array = (array * 255 + 32767) // 65535
        gray = array.astype(np.uint8)
        return np.dstack([gray, gray, gray]), None

    has_alpha = mode in ("RGBA", "LA", "PA", "RGBa", "La") or "transparency" in image.info
    if has_alpha:
        rgba = np.asarray(image.convert("RGBA"))
        return rgba[..., :3], np.ascontiguousarray(rgba[..., 3])

    return np.asarray(image.convert("RGB")), None  # also handles L, 1, P, CMYK
