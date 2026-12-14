"""
Helpers shared by all services.

Three ways an operation can treat transparency (alpha):

  apply_to_color     colour-only operations (brightness, threshold, ...):
                     alpha is carried through UNCHANGED.
  apply_geometry     operations that move pixels without mixing them (flip, 90-degree
                     rotation, crop): the same move is applied to colour AND alpha.
  apply_interpolating operations that MIX neighbouring pixels (resize, any-angle
                     rotation, blur): done on "premultiplied" colours so that the
                     colour hidden under transparent pixels cannot bleed into the
                     visible edge (otherwise edges get dark or grey halos).
"""

import numbers

import cv2
import numpy as np

from app.errors import InvalidParameterError
from app.imaging.model import ImageData

_STRIP_ROWS = 256  # un-premultiply in strips so big images do not need huge temporary arrays


def apply_to_color(image: ImageData, func) -> ImageData:
    return image.replace(bgr=func(image.bgr))


def apply_geometry(image: ImageData, func) -> ImageData:
    alpha = None if image.alpha is None else func(image.alpha)
    return image.replace(bgr=func(image.bgr), alpha=alpha)


def apply_interpolating(image: ImageData, func) -> ImageData:
    """`func` maps an array (uint8 or uint16, 2-D or 3-D) to a new array, e.g. cv2.resize."""
    if image.alpha is None:
        return image.replace(bgr=func(image.bgr))

    premultiplied = image.bgr.astype(np.uint16)
    premultiplied *= image.alpha[..., None]  # colour * alpha (max 255 * 255 fits in uint16)
    new_premultiplied = func(premultiplied)
    new_alpha = func(image.alpha)
    del premultiplied
    new_bgr = _unpremultiply(new_premultiplied, new_alpha)
    return image.replace(bgr=new_bgr, alpha=new_alpha)


def _unpremultiply(premultiplied, alpha):
    result = np.zeros(premultiplied.shape, np.uint8)
    for start in range(0, premultiplied.shape[0], _STRIP_ROWS):
        stop = start + _STRIP_ROWS
        alpha_strip = alpha[start:stop].astype(np.uint32)
        denominator = np.maximum(alpha_strip, 1)[..., None]
        strip = (premultiplied[start:stop].astype(np.uint32) + denominator // 2) // denominator
        np.minimum(strip, 255, out=strip)
        strip[alpha_strip == 0] = 0  # fully transparent: colour is meaningless
        result[start:stop] = strip
    return result


def gray_to_bgr(gray):
    return cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)


# --- parameter checks (raise a friendly 422 error) -------------------------


def check_number(name, value, minimum, maximum):
    if isinstance(value, bool) or not isinstance(value, numbers.Real) or value != value:
        raise InvalidParameterError(f"{name} must be a number.")
    if not minimum <= value <= maximum:
        raise InvalidParameterError(f"{name} must be between {minimum} and {maximum} (got {value}).")
    return value


def check_int(name, value, minimum, maximum):
    if isinstance(value, bool) or not isinstance(value, numbers.Integral):
        raise InvalidParameterError(f"{name} must be a whole number.")
    if not minimum <= value <= maximum:
        raise InvalidParameterError(f"{name} must be between {minimum} and {maximum} (got {value}).")
    return int(value)


def check_odd(name, value, minimum, maximum):
    value = check_int(name, value, minimum, maximum)
    if value % 2 == 0:
        raise InvalidParameterError(f"{name} must be an odd number such as 3, 5, 7 (got {value}).")
    return value
