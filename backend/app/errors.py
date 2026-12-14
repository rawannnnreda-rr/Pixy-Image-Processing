"""
Pixy errors
===========

Every problem the user can cause (bad file, bad option) is a PixyError with:
  * status_code - the HTTP status that will be sent
  * code        - a short machine-readable name (the frontend can react to it)
  * message     - a human-readable sentence

These classes know nothing about FastAPI, so the image code can raise them and
the web layer (api/handlers.py) turns them into JSON responses.
"""


class PixyError(Exception):
    status_code = 500
    code = "processing_failed"
    default_message = "The image could not be processed."

    def __init__(self, message=None, *, errors=None):
        self.message = message or self.default_message
        self.errors = errors
        super().__init__(self.message)


class InvalidImageError(PixyError):
    status_code = 400
    code = "invalid_image"
    default_message = "Invalid image: the file could not be read as an image."


class UnsupportedFormatError(PixyError):
    status_code = 415
    code = "unsupported_format"
    default_message = "Unsupported image format. Please use PNG, JPEG or WebP."


class FileTooLargeError(PixyError):
    status_code = 413
    code = "file_too_large"
    default_message = "The uploaded file is too large."


class ImageTooLargeError(PixyError):
    status_code = 413
    code = "image_too_large"
    default_message = "The image has too many pixels."


class InvalidParameterError(PixyError):
    status_code = 422
    code = "invalid_parameter"
    default_message = "One of the options has an invalid value."


class ProcessingError(PixyError):
    status_code = 500
    code = "processing_failed"
    default_message = "Something went wrong while processing the image."


def error_payload(error):
    """The JSON body sent to the browser. 'detail' keeps the old FastAPI shape."""
    body = {"detail": error.message, "code": error.code}
    if error.errors:
        body["errors"] = error.errors
    return body
