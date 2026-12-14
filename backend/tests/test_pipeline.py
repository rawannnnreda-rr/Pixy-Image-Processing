"""bytes in -> operation -> bytes out, including the safety net."""

import unittest
from unittest import mock

import cv2
import numpy as np

from app.api import pipeline
from app.config import Settings
from app.errors import InvalidImageError, InvalidParameterError, ProcessingError
from app.services import adjust, transform
from tests import factories as f

SETTINGS = Settings()


class ProcessImageTests(unittest.TestCase):
    def test_png_in_png_out_with_correct_facts(self):
        data = f.png_bytes(f.gradient_rgb(64, 48))
        result = pipeline.process_image(data, lambda img: transform.resize(img, 32, 24), pipeline.OutputOptions(), SETTINGS, name="t")
        self.assertEqual(result.media_type, "image/png")
        self.assertEqual((result.width, result.height, result.has_alpha), (32, 24, False))
        self.assertEqual(result.content[:8], b"\x89PNG\r\n\x1a\n")

    def test_identity_keeps_png_pixels_exactly(self):
        rgb = f.gradient_rgb()
        result = pipeline.process_image(f.png_bytes(rgb), lambda img: img, pipeline.OutputOptions(), SETTINGS, name="t")
        self.assertTrue(np.array_equal(f.decode(result.content).bgr, rgb[..., ::-1]))

    def test_transparency_survives_a_whole_chain_of_operations(self):
        rgba = f.red_square_on_transparent()
        data = f.rgba_png_bytes(rgba)
        current = data
        for operation in (
            lambda img: adjust.brightness(img, 20),
            lambda img: transform.flip(img, "horizontal"),
            lambda img: transform.rotate(img, 90),
            lambda img: adjust.grayscale(img),
        ):
            result = pipeline.process_image(current, operation, pipeline.OutputOptions(), SETTINGS, name="chain")
            self.assertTrue(result.has_alpha)
            current = result.content
        final = f.decode(current)
        self.assertTrue(final.has_alpha)
        self.assertEqual(int((final.alpha == 255).sum()), 20 * 20)  # the square is still there, the rest still invisible

    def test_jpeg_output_never_claims_transparency(self):
        data = f.rgba_png_bytes(f.red_square_on_transparent())
        result = pipeline.process_image(data, lambda img: img, pipeline.OutputOptions("jpeg", 80), SETTINGS, name="t")
        self.assertEqual(result.media_type, "image/jpeg")
        self.assertEqual(result.extension, ".jpg")
        self.assertFalse(result.has_alpha)

    def test_user_errors_pass_through_unchanged(self):
        with self.assertRaises(InvalidImageError):
            pipeline.process_image(b"junk", lambda img: img, pipeline.OutputOptions(), SETTINGS, name="t")
        with self.assertRaises(InvalidParameterError):
            pipeline.process_image(
                f.png_bytes(f.gradient_rgb()), lambda img: adjust.brightness(img, 999), pipeline.OutputOptions(), SETTINGS, name="t"
            )


class SafetyNetTests(unittest.TestCase):
    def test_unexpected_exceptions_become_a_generic_processing_error(self):
        def boom():
            raise ZeroDivisionError("secret internal detail")

        with self.assertLogs("pixy", level="ERROR"), self.assertRaises(ProcessingError) as caught:
            pipeline.run_guarded("test", boom)
        self.assertNotIn("secret", caught.exception.message)  # details are logged, never sent to the user
        self.assertEqual(caught.exception.status_code, 500)

    def test_opencv_errors_are_wrapped(self):
        def boom():
            raise cv2.error("OpenCV exploded")

        with self.assertLogs("pixy", level="ERROR"), self.assertRaises(ProcessingError):
            pipeline.run_guarded("test", boom)

    def test_memory_errors_get_a_helpful_message(self):
        def boom():
            raise MemoryError()

        with self.assertLogs("pixy", level="ERROR"), self.assertRaises(ProcessingError) as caught:
            pipeline.run_guarded("test", boom)
        self.assertIn("smaller image", caught.exception.message)

    def test_pixy_errors_are_not_logged_as_crashes(self):
        with self.assertNoLogs("pixy", level="ERROR"), self.assertRaises(InvalidParameterError):
            pipeline.run_guarded("test", lambda: (_ for _ in ()).throw(InvalidParameterError("bad")))

    def test_return_value_is_passed_through(self):
        self.assertEqual(pipeline.run_guarded("test", lambda: 42), 42)


class AnalyzeAndHeadersTests(unittest.TestCase):
    def test_analyze_returns_the_analyzer_result(self):
        result = pipeline.analyze_image(f.png_bytes(f.gradient_rgb(64, 48)), lambda img: {"w": img.width}, SETTINGS, name="t")
        self.assertEqual(result, {"w": 64})

    def test_analyze_rejects_bad_files(self):
        with self.assertRaises(InvalidImageError):
            pipeline.analyze_image(b"", lambda img: {}, SETTINGS, name="t")

    def test_response_headers(self):
        result = pipeline.ProcessedImage(b"x", "image/png", ".png", 30, 20, True)
        headers = pipeline.response_headers(result)
        self.assertEqual(headers["X-Image-Width"], "30")
        self.assertEqual(headers["X-Image-Height"], "20")
        self.assertEqual(headers["X-Image-Has-Alpha"], "true")
        self.assertEqual(headers["Content-Disposition"], 'inline; filename="pixy-result.png"')
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertTrue(pipeline.response_headers(result, "attachment")["Content-Disposition"].startswith("attachment"))

    def test_every_custom_header_is_exposed_to_the_browser(self):
        result = pipeline.ProcessedImage(b"x", "image/png", ".png", 1, 1, False)
        custom = [name for name in pipeline.response_headers(result) if name.startswith("X-") or name == "Content-Disposition"]
        for name in custom:
            self.assertIn(name, pipeline.EXPOSED_HEADERS)


if __name__ == "__main__":
    unittest.main()
