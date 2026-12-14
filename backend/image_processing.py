import cv2
import numpy as np


# 1. Read Image
def read_image(image_bytes):
    image_array = np.frombuffer(image_bytes, np.uint8)
    image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)

    if image is None:
        raise ValueError("Invalid image file")

    return image


# 2. Convert BGR to RGB
def convert_to_rgb(image):
    return cv2.cvtColor(image, cv2.COLOR_BGR2RGB)


# 3. Resize Image
def resize_image(image, width=340, height=200):
    return cv2.resize(image, (width, height))


# 4. Rotate Image 90 Counterclockwise
def rotate_image(image):
    return cv2.rotate(
        image,
        cv2.ROTATE_90_COUNTERCLOCKWISE
    )


# 5. Convert to Grayscale
def convert_to_grayscale(image):
    return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)


# 6. Binary Threshold
def apply_threshold(image, threshold_value=128):
    gray = convert_to_grayscale(image)

    _, binary = cv2.threshold(
        gray,
        threshold_value,
        255,
        cv2.THRESH_BINARY
    )

    return binary