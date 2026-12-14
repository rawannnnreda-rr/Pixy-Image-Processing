"""Threshold, blurs, sharpen, edge detection."""

import unittest

import numpy as np

from app.errors import InvalidParameterError
from app.services import filters
from tests import factories as f


def grey_image(value, width=20, height=20, alpha=None):
    return f.make_image(f.solid_rgb((value, value, value), width, height), alpha)


def step_edge_image():
    """Dark left half (50), bright right half (200); the edge is between x=19 and x=20."""
    rgb = np.zeros((40, 40, 3), np.uint8)
    rgb[:, :20] = 50
    rgb[:, 20:] = 200
    return f.make_image(rgb)


def noisy_image(seed=1):
    return f.make_image(np.random.default_rng(seed).integers(0, 256, (40, 40, 3), dtype=np.uint8))


class ThresholdTests(unittest.TestCase):
    def test_only_black_and_white(self):
        result = filters.threshold(f.make_image(f.gradient_rgb()), 100)
        self.assertEqual(set(np.unique(result.bgr).tolist()), {0, 255})

    def test_boundary_is_strictly_greater_than(self):
        self.assertEqual(int(filters.threshold(grey_image(128), 128).bgr[0, 0, 0]), 0)
        self.assertEqual(int(filters.threshold(grey_image(129), 128).bgr[0, 0, 0]), 255)

    def test_extremes(self):
        image = f.make_image(f.gradient_rgb())
        self.assertTrue(np.all(filters.threshold(image, 255).bgr == 0))
        result = filters.threshold(grey_image(1), 0)
        self.assertTrue(np.all(result.bgr == 255))

    def test_default_is_128(self):
        image = f.make_image(f.gradient_rgb())
        self.assertTrue(np.array_equal(filters.threshold(image).bgr, filters.threshold(image, 128).bgr))

    def test_alpha_is_kept(self):
        image = grey_image(200, alpha=np.full((20, 20), 33, np.uint8))
        self.assertTrue(np.all(filters.threshold(image).alpha == 33))

    def test_invalid_values(self):
        for value in (-1, 256, 12.5, "x"):
            with self.subTest(value=value), self.assertRaises(InvalidParameterError):
                filters.threshold(grey_image(10), value)


class GaussianBlurTests(unittest.TestCase):
    def test_kernel_1_changes_nothing(self):
        image = noisy_image()
        self.assertIs(filters.gaussian_blur(image, 1), image)

    def test_constant_image_is_unchanged(self):
        image = grey_image(90)
        self.assertTrue(np.array_equal(filters.gaussian_blur(image, 9).bgr, image.bgr))

    def test_noise_is_reduced(self):
        image = noisy_image()
        self.assertLess(filters.gaussian_blur(image, 7).bgr.std(), image.bgr.std() / 2)

    def test_bigger_kernel_blurs_more(self):
        image = noisy_image()
        self.assertLess(filters.gaussian_blur(image, 15).bgr.std(), filters.gaussian_blur(image, 3).bgr.std())

    def test_size_and_dtype_are_kept(self):
        result = filters.gaussian_blur(noisy_image(), 5)
        self.assertEqual(result.bgr.shape, (40, 40, 3))
        self.assertEqual(result.bgr.dtype, np.uint8)

    def test_even_and_out_of_range_kernels(self):
        for size in (2, 4, 0, -3, 101, 3.5):
            with self.subTest(size=size), self.assertRaises(InvalidParameterError):
                filters.gaussian_blur(noisy_image(), size)

    def test_transparent_images_keep_clean_edges(self):
        image = f.make_image_from_rgba(f.red_square_on_transparent())
        result = filters.gaussian_blur(image, 9)
        visible = result.bgr[result.alpha >= 20].astype(int)  # alpha 0 pixels hold meaningless colour
        self.assertLessEqual(np.abs(visible - [0, 0, 255]).max(), 3)
        self.assertGreater(int(result.alpha[20, 8]), 0)  # transparency softened outward (2 px outside the square)
        self.assertLess(int(result.alpha[10, 10]), 255)  # ... and inward at the edge


class MedianBlurTests(unittest.TestCase):
    def test_removes_salt_and_pepper_noise(self):
        rgb = f.solid_rgb((100, 100, 100), 30, 30)
        for y, x in [(5, 5), (10, 20), (22, 8), (15, 15)]:
            rgb[y, x] = 255
        rgb[3, 25] = 0
        result = filters.median_blur(f.make_image(rgb), 5)
        self.assertTrue(np.all(result.bgr == 100))

    def test_edges_stay_sharp(self):
        result = filters.median_blur(step_edge_image(), 5)
        self.assertEqual(int(result.bgr[20, 19, 0]), 50)
        self.assertEqual(int(result.bgr[20, 20, 0]), 200)

    def test_invalid_kernels(self):
        for size in (1, 4, 33, 2, 5.5):
            with self.subTest(size=size), self.assertRaises(InvalidParameterError):
                filters.median_blur(noisy_image(), size)

    def test_alpha_is_untouched(self):
        alpha = np.arange(400, dtype=np.uint16).reshape(20, 20).astype(np.uint8)
        result = filters.median_blur(grey_image(50, alpha=alpha), 3)
        self.assertTrue(np.array_equal(result.alpha, alpha))


class SharpenTests(unittest.TestCase):
    def test_zero_amount_changes_nothing(self):
        image = noisy_image()
        self.assertIs(filters.sharpen(image, 0), image)

    def test_flat_image_is_unchanged(self):
        image = grey_image(77)
        self.assertTrue(np.array_equal(filters.sharpen(image, 2).bgr, image.bgr))

    def test_edges_get_more_contrast(self):
        image = step_edge_image()
        result = filters.sharpen(image, 1.0, 1.0)
        self.assertGreater(int(result.bgr[20, 20, 0]), 200)  # bright side next to the edge overshoots
        self.assertLess(int(result.bgr[20, 19, 0]), 50)  # dark side next to the edge undershoots
        self.assertEqual(int(result.bgr[20, 5, 0]), 50)  # far from the edge: unchanged

    def test_extreme_strength_clips_instead_of_wrapping(self):
        result = filters.sharpen(step_edge_image(), 5, 10)
        self.assertEqual(result.bgr.dtype, np.uint8)
        self.assertEqual(int(result.bgr[20, 20, 0]), 255)
        self.assertEqual(int(result.bgr[20, 19, 0]), 0)

    def test_invalid_values(self):
        for amount, radius in [(-1, 1), (6, 1), (1, 0.1), (1, 11), ("x", 1)]:
            with self.subTest(amount=amount, radius=radius), self.assertRaises(InvalidParameterError):
                filters.sharpen(noisy_image(), amount, radius)


class EdgeTests(unittest.TestCase):
    def test_flat_image_has_no_edges_for_every_method(self):
        for method in filters.EDGE_METHODS:
            with self.subTest(method=method):
                self.assertTrue(np.all(filters.edges(grey_image(120), method).bgr == 0))

    def test_canny_finds_the_step_edge(self):
        result = filters.edges(step_edge_image(), "canny", 50, 150)
        columns = np.where(result.bgr[..., 0].any(axis=0))[0]
        self.assertGreater(len(columns), 0)
        self.assertTrue(columns.min() >= 16 and columns.max() <= 23, columns.tolist())
        self.assertEqual(set(np.unique(result.bgr).tolist()) - {0, 255}, set())

    def test_sobel_and_laplacian_peak_at_the_edge(self):
        for method in ("sobel", "laplacian"):
            with self.subTest(method=method):
                result = filters.edges(step_edge_image(), method)
                self.assertEqual(int(result.bgr.max()), 255)
                columns = np.where(result.bgr[..., 0].max(axis=0) == 255)[0]
                self.assertTrue(all(17 <= c <= 22 for c in columns), columns.tolist())
                self.assertEqual(int(result.bgr[20, 3, 0]), 0)  # far from the edge

    def test_output_is_three_equal_channels(self):
        result = filters.edges(noisy_image(), "sobel")
        self.assertTrue(np.array_equal(result.bgr[..., 0], result.bgr[..., 2]))

    def test_alpha_is_kept(self):
        image = f.make_image(f.gradient_rgb(), np.full((48, 64), 9, np.uint8))
        self.assertTrue(np.all(filters.edges(image).alpha == 9))

    def test_invalid_arguments(self):
        with self.assertRaises(InvalidParameterError):
            filters.edges(noisy_image(), "prewitt")
        with self.assertRaises(InvalidParameterError):
            filters.edges(noisy_image(), "canny", 200, 100)
        with self.assertRaises(InvalidParameterError):
            filters.edges(noisy_image(), "canny", 100, 100)
        with self.assertRaises(InvalidParameterError):
            filters.edges(noisy_image(), "canny", -1, 100)

    def test_low_high_are_ignored_for_other_methods(self):
        filters.edges(noisy_image(), "sobel", 500, 10)  # would be invalid for canny; must not raise


if __name__ == "__main__":
    unittest.main()
