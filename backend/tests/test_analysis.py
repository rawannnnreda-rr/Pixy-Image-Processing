"""Image information and histogram."""

import unittest

import numpy as np

from app.services import analysis
from tests import factories as f


class InfoTests(unittest.TestCase):
    def test_basic_facts_from_a_decoded_png(self):
        data = f.png_bytes(f.gradient_rgb(64, 48))
        info = analysis.image_info(f.decode(data))
        self.assertEqual((info["width"], info["height"]), (64, 48))
        self.assertEqual(info["format"], "PNG")
        self.assertEqual(info["original_mode"], "RGB")
        self.assertEqual(info["file_size_bytes"], len(data))
        self.assertFalse(info["has_alpha"])
        self.assertFalse(info["has_transparent_pixels"])
        self.assertAlmostEqual(info["megapixels"], 0.003, places=3)
        self.assertAlmostEqual(info["aspect_ratio"], 64 / 48, places=3)

    def test_average_colour_of_a_solid_image(self):
        info = analysis.image_info(f.make_image(f.solid_rgb((10, 200, 30))))
        self.assertEqual(info["average_color"], {"r": 10, "g": 200, "b": 30, "hex": "#0ac81e"})

    def test_transparent_pixels_are_ignored_in_the_average(self):
        rgba = np.zeros((10, 10, 4), np.uint8)
        rgba[:, :5] = (255, 0, 0, 255)  # opaque red on the left
        rgba[:, 5:] = (0, 0, 255, 0)  # invisible blue on the right
        info = analysis.image_info(f.make_image_from_rgba(rgba))
        self.assertEqual((info["average_color"]["r"], info["average_color"]["g"], info["average_color"]["b"]), (255, 0, 0))
        self.assertTrue(info["has_alpha"])
        self.assertTrue(info["has_transparent_pixels"])

    def test_opaque_rgba_is_not_transparent(self):
        rgba = np.full((6, 6, 4), 255, np.uint8)
        info = analysis.image_info(f.make_image_from_rgba(rgba))
        self.assertTrue(info["has_alpha"])
        self.assertFalse(info["has_transparent_pixels"])

    def test_fully_transparent_image(self):
        info = analysis.image_info(f.make_image_from_rgba(np.zeros((6, 6, 4), np.uint8)))
        self.assertEqual(info["average_color"]["hex"], "#000000")
        self.assertEqual(info["mean_brightness"], 0.0)

    def test_brightness_of_white_and_black(self):
        self.assertEqual(analysis.image_info(f.make_image(f.solid_rgb((255, 255, 255))))["mean_brightness"], 255.0)
        self.assertEqual(analysis.image_info(f.make_image(f.solid_rgb((0, 0, 0))))["mean_brightness"], 0.0)

    def test_phone_photo_reports_the_upright_size(self):
        info = analysis.image_info(f.decode(f.png_with_orientation_bytes(f.gradient_rgb(40, 20), 6)))
        self.assertEqual((info["width"], info["height"]), (20, 40))


class HistogramTests(unittest.TestCase):
    def test_structure(self):
        result = analysis.histogram(f.make_image(f.gradient_rgb()))
        self.assertEqual(result["bins"], 256)
        self.assertEqual(set(result["channels"]), {"red", "green", "blue", "luminance"})
        for counts in result["channels"].values():
            self.assertEqual(len(counts), 256)

    def test_every_channel_adds_up_to_the_pixel_count(self):
        result = analysis.histogram(f.make_image(f.gradient_rgb(64, 48)))
        self.assertEqual(result["pixel_count"], 64 * 48)
        for counts in result["channels"].values():
            self.assertEqual(sum(counts), 64 * 48)

    def test_pure_red_image(self):
        result = analysis.histogram(f.make_image(f.solid_rgb((255, 0, 0), 10, 10)))
        channels = result["channels"]
        self.assertEqual(channels["red"][255], 100)
        self.assertEqual(channels["green"][0], 100)
        self.assertEqual(channels["blue"][0], 100)

    def test_channels_are_not_mixed_up(self):
        result = analysis.histogram(f.make_image(f.solid_rgb((10, 20, 30), 4, 4)))
        self.assertEqual(result["channels"]["red"][10], 16)
        self.assertEqual(result["channels"]["green"][20], 16)
        self.assertEqual(result["channels"]["blue"][30], 16)

    def test_transparent_pixels_are_excluded(self):
        rgba = np.zeros((10, 10, 4), np.uint8)
        rgba[:5] = (255, 0, 0, 255)
        result = analysis.histogram(f.make_image_from_rgba(rgba))
        self.assertEqual(result["pixel_count"], 50)
        self.assertEqual(sum(result["channels"]["red"]), 50)
        self.assertEqual(result["channels"]["red"][255], 50)
        self.assertEqual(result["channels"]["red"][0], 0)  # the invisible black pixels are not counted

    def test_white_image_luminance(self):
        result = analysis.histogram(f.make_image(f.solid_rgb((255, 255, 255), 5, 5)))
        self.assertEqual(result["channels"]["luminance"][255], 25)

    def test_values_are_plain_python_ints(self):
        counts = analysis.histogram(f.make_image(f.gradient_rgb()))["channels"]["red"]
        self.assertTrue(all(type(value) is int for value in counts))


if __name__ == "__main__":
    unittest.main()
