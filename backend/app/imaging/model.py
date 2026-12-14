"""
ImageData - the one image type used inside Pixy
===============================================

Rules (they remove a whole family of bugs):

  * `bgr`   is ALWAYS a uint8 array of shape (height, width, 3) in OpenCV's
            B, G, R order. Nothing else is ever passed to the services.
  * `alpha` is the transparency layer, a uint8 array (height, width), or None
            when the image has no transparency. 255 = opaque, 0 = invisible.

Keeping alpha separate means colour operations (brightness, blur, ...) can never
damage it by accident.
"""

from dataclasses import dataclass, field, replace

import numpy as np


@dataclass(frozen=True)
class SourceInfo:
    """Facts about the ORIGINAL uploaded file (used by the /analysis/info endpoint)."""

    format: str | None = None  # "PNG", "JPEG" or "WEBP"
    mode: str | None = None  # Pillow mode of the original file: "RGB", "RGBA", "P", ...
    file_size: int | None = None  # bytes


@dataclass(frozen=True, eq=False)
class ImageData:
    bgr: np.ndarray
    alpha: np.ndarray | None = None
    source: SourceInfo = field(default_factory=SourceInfo)

    def __post_init__(self):
        bgr = self.bgr
        if bgr.dtype != np.uint8 or bgr.ndim != 3 or bgr.shape[2] != 3:
            raise ValueError("ImageData.bgr must be a uint8 array of shape (height, width, 3)")
        if self.alpha is not None:
            if self.alpha.dtype != np.uint8 or self.alpha.shape != bgr.shape[:2]:
                raise ValueError("ImageData.alpha must be a uint8 array of shape (height, width)")

    @property
    def width(self):
        return int(self.bgr.shape[1])

    @property
    def height(self):
        return int(self.bgr.shape[0])

    @property
    def has_alpha(self):
        return self.alpha is not None

    def replace(self, **changes):
        """A copy with some fields swapped (the original is never modified)."""
        return replace(self, **changes)
