"""Brightness, contrast, saturation, grayscale, channel swap."""

import unittest

import cv2
import numpy as np

from app.errors import InvalidParameterError
from app.services import adjust
from tests import factories as f


def ramp_image():
    """Every grey level 0..255 once, with an alpha layer."""
    levels = np.arange(256, dtype=np.uint8)
    rgb = np.dstack([np.tile(levels, (4, 1))] * 3)
    alpha = np.tile(np.linspace(0, 255, 256).astype(np.uint8), (4, 1))
    return f.make_image(rgb, alpha)


class BrightnessTests(unittest.TestCase):
    def test_zero_changes_nothing(self):
        image = ramp_image()
        self.assertIs(adjust.brightness(image, 0), image)

    def test_extremes(self):
        image = f.make_image(f.gradient_rgb())
        self.assertTrue(np.all(adjust.brightness(image, 100).bgr == 255))
        self.assertTrue(np.all(adjust.brightness(image, -100).bgr == 0))

    def test_adds_the_expected_amount(self):
        image = f.make_image(f.solid_rgb((100, 100, 100)))
        self.assertEqual(adjust.brightness(image, 20).bgr[0, 0, 0], 151)  # 100 + 20% of 255 = 151
        self.assertEqual(adjust.brightness(image, -20).bgr[0, 0, 0], 49)

    def test_no_wrap_around_at_the_edges(self):
        high = f.make_image(f.solid_rgb((250, 250, 250)))
        self.assertEqual(int(adjust.brightness(high, 10).bgr[0, 0, 0]), 255)  # NOT 250 + 25 - 256 = 19
        low = f.make_image(f.solid_rgb((5, 5, 5)))
        self.assertEqual(int(adjust.brightness(low, -10).bgr[0, 0, 0]), 0)  # NOT 5 - 25 + 256

    def test_never_decreases_with_more_brightness(self):
        image = ramp_image()
        for value in (-60, -10, 10, 60):
            with self.subTest(value=value):
                row = adjust.brightness(image, value).bgr[0, :, 0].astype(int)
                self.assertTrue(np.all(np.diff(row) >= 0))

    def test_alpha_is_untouched_and_original_unmodified(self):
        image = ramp_image()
        before = image.bgr.copy()
        result = adjust.brightness(image, 40)
        self.assertTrue(np.array_equal(result.alpha, image.alpha))
        self.assertTrue(np.array_equal(image.bgr, before))

    def test_invalid_values(self):
        image = ramp_image()
        for value in (101, -101, "x", None, float("nan")):
            with self.subTest(value=value), self.assertRaises(InvalidParameterError):
                adjust.brightness(image, value)


class ContrastTests(unittest.TestCase):
    def test_zero_changes_nothing(self):
        image = ramp_image()
        self.assertIs(adjust.contrast(image, 0), image)

    def test_minus_100_is_flat_grey(self):
        result = adjust.contrast(f.make_image(f.gradient_rgb()), -100)
        self.assertTrue(np.all(result.bgr == 128))

    def test_plus_100_triples_the_distance_from_mid_grey(self):
        image = f.make_image(f.solid_rgb((100, 128, 200)))  # RGB
        result = adjust.contrast(image, 100).bgr[0, 0].tolist()  # BGR
        self.assertEqual(result, [255, 128, 44])  # blue 200 -> 255 (clipped), green 128 stays, red 100 -> 44

    def test_mid_grey_never_moves(self):
        image = f.make_image(f.solid_rgb((128, 128, 128)))
        for value in (-80, -20, 30, 90):
            self.assertEqual(int(adjust.contrast(image, value).bgr[0, 0, 0]), 128)

    def test_alpha_is_untouched(self):
        image = ramp_image()
        self.assertTrue(np.array_equal(adjust.contrast(image, 50).alpha, image.alpha))

    def test_invalid_value(self):
        with self.assertRaises(InvalidParameterError):
            adjust.contrast(ramp_image(), 150)


def chroma(bgr_pixel):
    return int(max(bgr_pixel)) - int(min(bgr_pixel))


class SaturationTests(unittest.TestCase):
    def test_zero_changes_nothing(self):
        image = f.make_image(f.gradient_rgb())
        self.assertIs(adjust.saturation(image, 0), image)

    def test_minus_100_gives_pure_grey(self):
        result = adjust.saturation(f.make_image(f.gradient_rgb()), -100)
        self.assertTrue(np.array_equal(result.bgr[..., 0], result.bgr[..., 1]))
        self.assertTrue(np.array_equal(result.bgr[..., 1], result.bgr[..., 2]))

    def test_plus_makes_colours_stronger(self):
        image = f.make_image(f.solid_rgb((200, 100, 100)))
        before = chroma(image.bgr[0, 0])
        after = chroma(adjust.saturation(image, 60).bgr[0, 0])
        self.assertGreater(after, before)

    def test_minus_makes_colours_weaker(self):
        image = f.make_image(f.solid_rgb((200, 100, 100)))
        self.assertLess(chroma(adjust.saturation(image, -50).bgr[0, 0]), chroma(image.bgr[0, 0]))

    def test_grey_pixels_stay_grey(self):
        image = f.make_image(f.solid_rgb((128, 128, 128)))
        result = adjust.saturation(image, 80)
        self.assertEqual(result.bgr[0, 0].tolist(), [128, 128, 128])

    def test_hue_is_preserved_for_red(self):
        result = adjust.saturation(f.make_image(f.solid_rgb((200, 100, 100))), 100)
        b, g, r = result.bgr[0, 0].astype(int)
        self.assertTrue(r > g and r > b)  # still red

    def test_alpha_is_untouched(self):
        image = f.make_image(f.gradient_rgb(), np.arange(48 * 64, dtype=np.uint16).reshape(48, 64).astype(np.uint8))
        self.assertTrue(np.array_equal(adjust.saturation(image, 40).alpha, image.alpha))

    def test_invalid_value(self):
        with self.assertRaises(InvalidParameterError):
            adjust.saturation(f.make_image(f.gradient_rgb()), -101)


class GrayscaleTests(unittest.TestCase):
    def test_all_channels_equal_and_match_opencv(self):
        image = f.make_image(f.gradient_rgb())
        result = adjust.grayscale(image)
        expected = cv2.cvtColor(image.bgr, cv2.COLOR_BGR2GRAY)
        for channel in range(3):
            self.assertTrue(np.array_equal(result.bgr[..., channel], expected))

    def test_idempotent(self):
        once = adjust.grayscale(f.make_image(f.gradient_rgb()))
        twice = adjust.grayscale(once)
        self.assertTrue(np.array_equal(once.bgr, twice.bgr))

    def test_alpha_is_kept(self):
        image = ramp_image()
        self.assertTrue(np.array_equal(adjust.grayscale(image).alpha, image.alpha))

    def test_white_and_black_stay(self):
        image = f.make_image(np.array([[[255, 255, 255], [0, 0, 0]]], np.uint8))
        self.assertEqual(adjust.grayscale(image).bgr[0].tolist(), [[255] * 3, [0] * 3])


class SwapRedBlueTests(unittest.TestCase):
    def test_channels_are_exchanged(self):
        image = f.make_image(f.solid_rgb((255, 0, 0)))  # red
        self.assertEqual(adjust.swap_red_blue(image).bgr[0, 0].tolist(), [255, 0, 0])  # now stored as blue

    def test_alpha_is_kept(self):
        image = ramp_image()
        self.assertTrue(np.array_equal(adjust.swap_red_blue(image).alpha, image.alpha))


if __name__ == "__main__":
    unittest.main()
