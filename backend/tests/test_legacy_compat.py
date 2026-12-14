"""
Old behaviour vs new behaviour.

The ORIGINAL image_processing.py (version 1) is loaded straight from the project and used
as the "answer key": the new engine must produce the same pixels for the old endpoints.
"""

import importlib.util
import unittest

import cv2
import numpy as np

from app.api import pipeline
from app.config import Settings
from app.services import adjust, filters, transform
from tests import factories as f

SETTINGS = Settings()
PNG = pipeline.OutputOptions()


def load_original_module():
    path = f.BACKEND_DIR / "image_processing.py"
    spec = importlib.util.spec_from_file_location("pixy_original_image_processing", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


original = load_original_module()


def new_result_as_bgr(data, operation):
    """Run the NEW pipeline and read the PNG answer back the way the OLD code reads images."""
    result = pipeline.process_image(data, operation, PNG, SETTINGS, name="compat")
    return cv2.imdecode(np.frombuffer(result.content, np.uint8), cv2.IMREAD_COLOR)


def as_gray(bgr3):
    assert np.array_equal(bgr3[..., 0], bgr3[..., 1]) and np.array_equal(bgr3[..., 1], bgr3[..., 2])
    return bgr3[..., 0]


class LegacyPngTests(unittest.TestCase):
    """PNG input: the new endpoints must give IDENTICAL pixels."""

    def setUp(self):
        self.data = f.png_bytes(f.gradient_rgb(120, 90))
        self.old = original.read_image(self.data)

    def test_resize_340_by_200(self):
        new = new_result_as_bgr(self.data, lambda img: transform.resize(img, 340, 200, interpolation=cv2.INTER_LINEAR))
        self.assertTrue(np.array_equal(new, original.resize_image(self.old)))

    def test_rotate_90_counterclockwise(self):
        new = new_result_as_bgr(self.data, lambda img: transform.rotate(img, -90))
        self.assertTrue(np.array_equal(new, original.rotate_image(self.old)))

    def test_grayscale(self):
        new = new_result_as_bgr(self.data, adjust.grayscale)
        self.assertTrue(np.array_equal(as_gray(new), original.convert_to_grayscale(self.old)))

    def test_threshold_128(self):
        new = new_result_as_bgr(self.data, lambda img: filters.threshold(img, 128))
        self.assertTrue(np.array_equal(as_gray(new), original.apply_threshold(self.old)))

    def test_rgb_channel_swap(self):
        swapped_old = original.convert_to_rgb(self.old)  # the old endpoint then encoded this array as if it were BGR
        ok, encoded = cv2.imencode(".png", swapped_old)
        expected = cv2.imdecode(encoded, cv2.IMREAD_COLOR)
        new = new_result_as_bgr(self.data, adjust.swap_red_blue)
        self.assertTrue(np.array_equal(new, expected))


class LegacyJpegTests(unittest.TestCase):
    """JPEG input: Pillow and OpenCV decode JPEG slightly differently, so allow a tiny difference."""

    def test_pixels_are_practically_identical(self):
        data = f.jpeg_bytes(f.gradient_rgb(120, 90), quality=90)
        old = original.read_image(data)
        new = new_result_as_bgr(data, lambda img: img)
        difference = np.abs(new.astype(int) - old.astype(int))
        self.assertEqual(new.shape, old.shape)
        self.assertLessEqual(difference.max(), 8)
        self.assertLess(difference.mean(), 1.0)

    def test_old_endpoints_on_jpeg(self):
        data = f.jpeg_bytes(f.gradient_rgb(120, 90), quality=90)
        old = original.read_image(data)
        new = new_result_as_bgr(data, lambda img: transform.rotate(img, -90))
        self.assertEqual(new.shape, original.rotate_image(old).shape)
        self.assertLess(np.abs(new.astype(int) - original.rotate_image(old).astype(int)).mean(), 1.0)


class LegacyBehaviourChangesTests(unittest.TestCase):
    """The documented differences: what is BETTER than before."""

    def test_old_code_threw_transparency_away_new_code_keeps_it(self):
        data = f.rgba_png_bytes(f.red_square_on_transparent())
        self.assertEqual(original.read_image(data).shape[2], 3)  # old: alpha lost
        result = pipeline.process_image(data, lambda img: transform.rotate(img, -90), PNG, SETTINGS, name="compat")
        self.assertTrue(result.has_alpha)  # new: alpha kept
        self.assertTrue(f.decode(result.content).has_alpha)

    def test_old_code_still_applies_phone_rotation_and_so_does_the_new_code(self):
        data = f.jpeg_with_orientation_bytes(f.gradient_rgb(40, 20), 6)
        self.assertEqual(original.read_image(data).shape[:2], (40, 20))
        self.assertEqual((f.decode(data).height, f.decode(data).width), (40, 20))


if __name__ == "__main__":
    unittest.main()
