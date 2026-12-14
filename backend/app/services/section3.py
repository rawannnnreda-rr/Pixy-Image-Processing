"""Section 3: Image Reading and Basic Image Processing."""

from app.imaging.model import ImageData
from app.services import adjust, filters, transform


def bgr_to_rgb_section3(image: ImageData) -> ImageData:
    """Swap BGR and RGB color channels."""
    return adjust.swap_red_blue(image)


def resize_section3(image: ImageData, width: int, height: int) -> ImageData:
    """Resize the image to fit inside the requested dimensions while preserving aspect ratio."""
    return transform.resize(
        image,
        width=width,
        height=height,
        keep_aspect=False,
    )


def rotate_section3(image: ImageData) -> ImageData:
    """Rotate the image 90 degrees counterclockwise."""
    return transform.rotate(image, angle=-90)


def grayscale_section3(image: ImageData) -> ImageData:
    """Convert the image to grayscale."""
    return adjust.grayscale(image)


def binary_section3(image: ImageData) -> ImageData:
    """Convert the image to binary using threshold 128."""
    return filters.threshold(image, value=128)