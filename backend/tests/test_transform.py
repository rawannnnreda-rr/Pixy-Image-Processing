"""Resize, rotate, flip, crop."""

import unittest

import cv2
import numpy as np

from app.errors import InvalidParameterError
from app.services import transform
from tests import factories as f


def with_alpha(width=60, height=40):
    rgb = f.gradient_rgb(width, height)
    alpha = np.full((height, width), 255, np.uint8)
    alpha[:, : width // 2] = 100
    return f.make_image(rgb, alpha)


class ResizeTests(unittest.TestCase):
    def setUp(self):
        self.image = f.make_image(f.gradient_rgb(60, 40))

    def test_exact_size(self):
        result = transform.resize(self.image, 30, 25)
        self.assertEqual((result.width, result.height), (30, 25))

    def test_enlarging(self):
        result = transform.resize(self.image, 120, 80)
        self.assertEqual((result.width, result.height), (120, 80))

    def test_keep_aspect_fits_inside_the_box(self):
        result = transform.resize(self.image, 100, 100, keep_aspect=True)
        self.assertEqual((result.width, result.height), (100, 67))
        result = transform.resize(self.image, 30, 100, keep_aspect=True)
        self.assertEqual((result.width, result.height), (30, 20))

    def test_same_size_returns_the_same_image(self):
        self.assertIs(transform.resize(self.image, 60, 40), self.image)

    def test_one_by_one(self):
        result = transform.resize(self.image, 1, 1)
        self.assertEqual((result.width, result.height), (1, 1))

    def test_invalid_sizes(self):
        for width, height in [(0, 10), (10, 0), (-5, 10), (2.5, 10), ("a", 10)]:
            with self.subTest(width=width, height=height), self.assertRaises(InvalidParameterError):
                transform.resize(self.image, width, height)

    def test_output_limits(self):
        with self.assertRaises(InvalidParameterError):
            transform.resize(self.image, 500, 10, max_side=100)
        with self.assertRaises(InvalidParameterError):
            transform.resize(self.image, 100, 100, max_pixels=5000)

    def test_alpha_is_resized_with_the_colour(self):
        result = transform.resize(with_alpha(), 30, 20)
        self.assertEqual(result.alpha.shape, (20, 30))
        self.assertEqual(result.bgr.shape, (20, 30, 3))

    def test_edges_of_transparent_images_do_not_turn_dark(self):
        image = f.make_image_from_rgba(f.red_square_on_transparent())  # red square, black transparent surroundings
        for size in (20, 13, 80):
            result = transform.resize(image, size, size)
            # pixels with alpha below ~8% are practically invisible, so rounding error there is meaningless
            visible = result.bgr[result.alpha >= 20].astype(int)
            self.assertGreater(len(visible), 0)
            self.assertLessEqual(np.abs(visible - [0, 0, 255]).max(), 3, f"size {size}")

    def test_explicit_interpolation_is_used(self):
        result = transform.resize(self.image, 340, 200, interpolation=cv2.INTER_LINEAR)
        expected = cv2.resize(self.image.bgr, (340, 200), interpolation=cv2.INTER_LINEAR)
        self.assertTrue(np.array_equal(result.bgr, expected))

    def test_original_is_not_modified(self):
        before = self.image.bgr.copy()
        transform.resize(self.image, 10, 10)
        self.assertTrue(np.array_equal(self.image.bgr, before))


class RotateTests(unittest.TestCase):
    def setUp(self):
        self.image = with_alpha(60, 40)

    def test_right_angles_are_exact_clockwise_rotations(self):
        for angle, turns in [(90, -1), (180, 2), (270, 1)]:
            with self.subTest(angle=angle):
                result = transform.rotate(self.image, angle)
                self.assertTrue(np.array_equal(result.bgr, np.rot90(self.image.bgr, k=turns)))
                self.assertTrue(np.array_equal(result.alpha, np.rot90(self.image.alpha, k=turns)))

    def test_90_swaps_width_and_height(self):
        result = transform.rotate(self.image, 90)
        self.assertEqual((result.width, result.height), (40, 60))

    def test_negative_angles_go_counterclockwise(self):
        a = transform.rotate(self.image, -90)
        b = transform.rotate(self.image, 270)
        self.assertTrue(np.array_equal(a.bgr, b.bgr))
        self.assertTrue(np.array_equal(a.bgr, np.rot90(self.image.bgr, k=1)))  # np.rot90 is counterclockwise

    def test_zero_and_full_turns_change_nothing(self):
        for angle in (0, 360, -360, 720):
            with self.subTest(angle=angle):
                self.assertIs(transform.rotate(self.image, angle), self.image)

    def test_angle_wraps_around(self):
        a = transform.rotate(self.image, 405)
        b = transform.rotate(self.image, 45)
        self.assertTrue(np.array_equal(a.bgr, b.bgr))

    def test_45_degrees_expands_the_canvas(self):
        result = transform.rotate(self.image, 45)
        self.assertEqual((result.width, result.height), (71, 71))  # (60 + 40) * cos 45 = 70.7

    def test_corners_become_transparent(self):
        result = transform.rotate(f.make_image(f.gradient_rgb(60, 40)), 45)  # source had NO alpha
        self.assertTrue(result.has_alpha)
        for y, x in [(0, 0), (0, -1), (-1, 0), (-1, -1)]:
            self.assertEqual(int(result.alpha[y, x]), 0)
        self.assertEqual(int(result.alpha[35, 35]), 255)  # the middle is still the picture

    def test_existing_transparency_is_kept(self):
        result = transform.rotate(self.image, 30)
        self.assertTrue(result.has_alpha)
        self.assertTrue(int(result.alpha.max()) == 255)

    def test_expand_false_keeps_the_canvas_size(self):
        result = transform.rotate(self.image, 30, expand=False)
        self.assertEqual((result.width, result.height), (60, 40))

    def test_colours_of_the_picture_survive_an_any_angle_rotation(self):
        solid = f.make_image(f.solid_rgb((10, 200, 30), 50, 50))  # BGR (30, 200, 10)
        result = transform.rotate(solid, 33)
        visible = result.bgr[result.alpha == 255].astype(int)
        self.assertLessEqual(np.abs(visible - [30, 200, 10]).max(), 1)

    def test_result_size_limit(self):
        with self.assertRaises(InvalidParameterError):
            transform.rotate(self.image, 45, max_side=50)

    def test_invalid_angle(self):
        for angle in ("abc", float("nan"), 99999):
            with self.subTest(angle=angle), self.assertRaises(InvalidParameterError):
                transform.rotate(self.image, angle)


class FlipTests(unittest.TestCase):
    def setUp(self):
        self.image = with_alpha()

    def test_horizontal(self):
        result = transform.flip(self.image, "horizontal")
        self.assertTrue(np.array_equal(result.bgr, np.fliplr(self.image.bgr)))
        self.assertTrue(np.array_equal(result.alpha, np.fliplr(self.image.alpha)))

    def test_vertical(self):
        result = transform.flip(self.image, "vertical")
        self.assertTrue(np.array_equal(result.bgr, np.flipud(self.image.bgr)))

    def test_both_equals_rotating_180(self):
        result = transform.flip(self.image, "both")
        self.assertTrue(np.array_equal(result.bgr, np.rot90(self.image.bgr, 2)))

    def test_flipping_twice_gives_the_original(self):
        twice = transform.flip(transform.flip(self.image, "horizontal"), "horizontal")
        self.assertTrue(np.array_equal(twice.bgr, self.image.bgr))

    def test_invalid_direction(self):
        with self.assertRaises(InvalidParameterError):
            transform.flip(self.image, "sideways")


class CropTests(unittest.TestCase):
    def setUp(self):
        self.image = with_alpha(60, 40)

    def test_exact_slice(self):
        result = transform.crop(self.image, 5, 7, 20, 10)
        self.assertTrue(np.array_equal(result.bgr, self.image.bgr[7:17, 5:25]))
        self.assertTrue(np.array_equal(result.alpha, self.image.alpha[7:17, 5:25]))
        self.assertEqual((result.width, result.height), (20, 10))

    def test_whole_image(self):
        result = transform.crop(self.image, 0, 0, 60, 40)
        self.assertTrue(np.array_equal(result.bgr, self.image.bgr))

    def test_single_pixel(self):
        result = transform.crop(self.image, 59, 39, 1, 1)
        self.assertEqual((result.width, result.height), (1, 1))

    def test_result_is_independent_of_the_original(self):
        result = transform.crop(self.image, 0, 0, 10, 10)
        result.bgr[...] = 0
        self.assertNotEqual(int(self.image.bgr[:10, :10].sum()), 0)

    def test_outside_the_image(self):
        for args in [(50, 0, 20, 10), (0, 35, 10, 10), (60, 0, 1, 1), (0, 0, 61, 40)]:
            with self.subTest(args=args), self.assertRaises(InvalidParameterError) as caught:
                transform.crop(self.image, *args)
            self.assertIn("60x40", str(caught.exception))

    def test_invalid_numbers(self):
        for args in [(-1, 0, 10, 10), (0, 0, 0, 10), (0, 0, 10, 0), (0, 0, 1.5, 10)]:
            with self.subTest(args=args), self.assertRaises(InvalidParameterError):
                transform.crop(self.image, *args)


if __name__ == "__main__":
    unittest.main()
