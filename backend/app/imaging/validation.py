"""Upload checks that happen BEFORE we try to decode anything."""

from app.errors import FileTooLargeError, ImageTooLargeError, InvalidImageError

CHUNK_SIZE = 1024 * 1024  # read uploads 1 MB at a time


def _megabytes(byte_count):
    return f"{byte_count / (1024 * 1024):g} MB"


def read_limited(stream, max_bytes, chunk_size=CHUNK_SIZE):
    """
    Read a file-like object completely, but stop with an error as soon as it is
    bigger than `max_bytes` (so a huge upload never fills the server's memory).
    """
    chunks = []
    total = 0
    while True:
        chunk = stream.read(chunk_size)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise FileTooLargeError(f"The file is larger than the {_megabytes(max_bytes)} limit.")
        chunks.append(chunk)
    return b"".join(chunks)


def ensure_not_empty(data):
    if not data:
        raise InvalidImageError("Invalid image: the uploaded file is empty.")


def ensure_upload_size(data, max_bytes):
    if len(data) > max_bytes:
        raise FileTooLargeError(f"The file is larger than the {_megabytes(max_bytes)} limit.")


def ensure_pixel_limit(width, height, max_pixels):
    if width * height > max_pixels:
        raise ImageTooLargeError(
            f"The image is {width}x{height} ({width * height / 1e6:.1f} megapixels); "
            f"the limit is {max_pixels / 1e6:g} megapixels."
        )
