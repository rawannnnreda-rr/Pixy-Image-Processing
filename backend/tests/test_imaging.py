"""Reading uploads (decode), checking them (validation) and writing results (encode)."""

import io
import unittest

import cv2
import numpy as np
from PIL import Image

from app.config import Settings
from app.errors import (
    FileTooLargeError,
    ImageTooLargeError,
    InvalidImageError,
    InvalidParameterError,
    UnsupportedFormatError,
)
from app.imaging.encode import composite_on_white, encode_image
from app.imaging.model import ImageData
from app.imaging.validation import read_limited
from tests import factories as f


class DecodeColourTests(unittest.TestCase):
    def test_png_pixels_are_exact_and_stored_as_bgr(self):
        rgb = f.gradient_rgb()
        image = f.decode(f.png_bytes(rgb))
        self.assertTrue(np.array_equal(image.bgr, rgb[..., ::-1]))
        self.assertIsNone(image.alpha)
        self.assertEqual((image.width, image.height), (64, 48))

    def test_pure_red_stays_red(self):
        image = f.decode(f.png_bytes(f.solid_rgb((255, 0, 0))))
        self.assertEqual(image.bgr[0, 0].tolist(), [0, 0, 255])  # BGR order

    def test_jpeg_is_close_to_the_original(self):
        rgb = f.gradient_rgb()
        image = f.decode(f.jpeg_bytes(rgb, quality=98))
        difference = np.abs(image.bgr.astype(int) - rgb[..., ::-1].astype(int))
        self.assertLess(difference.mean(), 4)
        self.assertEqual(image.source.format, "JPEG")

    def test_webp_lossless_is_exact(self):
        rgb = f.gradient_rgb()
        image = f.decode(f.webp_bytes(rgb))
        self.assertTrue(np.array_equal(image.bgr, rgb[..., ::-1]))
        self.assertEqual(image.source.format, "WEBP")

    def test_source_info_is_recorded(self):
        data = f.png_bytes(f.gradient_rgb())
        image = f.decode(data)
        self.assertEqual((image.source.format, image.source.mode, image.source.file_size), ("PNG", "RGB", len(data)))


class DecodeTransparencyTests(unittest.TestCase):
    def test_rgba_png_keeps_colour_and_alpha_exactly(self):
        rgba = f.red_square_on_transparent()
        rgba[0, 0] = (10, 20, 30, 77)  # a semi-transparent pixel
        image = f.decode(f.rgba_png_bytes(rgba))
        self.assertTrue(image.has_alpha)
        self.assertTrue(np.array_equal(image.alpha, rgba[..., 3]))
        self.assertEqual(image.bgr[0, 0].tolist(), [30, 20, 10])
        self.assertEqual(image.bgr[20, 20].tolist(), [0, 0, 255])

    def test_webp_with_alpha(self):
        image = f.decode(f.webp_bytes(f.red_square_on_transparent()))
        self.assertTrue(image.has_alpha)
        self.assertEqual(int(image.alpha[20, 20]), 255)
        self.assertEqual(int(image.alpha[0, 0]), 0)

    def test_gray_plus_alpha_png(self):
        gray = np.full((8, 8), 100, np.uint8)
        alpha = np.zeros((8, 8), np.uint8)
        alpha[:, 4:] = 255
        image = f.decode(f.gray_alpha_png_bytes(gray, alpha))
        self.assertTrue(np.array_equal(image.alpha, alpha))
        self.assertEqual(image.bgr[0, 0].tolist(), [100, 100, 100])

    def test_palette_png_with_transparency(self):
        image = f.decode(f.palette_png_transparent_bytes())
        self.assertTrue(image.has_alpha)
        self.assertEqual(int(image.alpha[0, 0]), 0)
        self.assertEqual(int(image.alpha[0, 7]), 255)
        self.assertEqual(image.bgr[0, 7].tolist(), [0, 0, 255])  # the red palette entry

    def test_opaque_formats_have_no_alpha(self):
        self.assertIsNone(f.decode(f.jpeg_bytes(f.gradient_rgb())).alpha)
        self.assertIsNone(f.decode(f.gray_png_bytes(np.zeros((8, 8), np.uint8))).alpha)


class DecodeUnusualModeTests(unittest.TestCase):
    def test_grayscale_png_becomes_three_equal_channels(self):
        gray = np.arange(64, dtype=np.uint8).reshape(8, 8)
        image = f.decode(f.gray_png_bytes(gray))
        for channel in range(3):
            self.assertTrue(np.array_equal(image.bgr[..., channel], gray))

    def test_16_bit_png_is_scaled_to_8_bit(self):
        values = np.zeros((4, 4), np.uint16)
        values[0, 0] = 65535
        values[0, 1] = 32768
        image = f.decode(f.png16_bytes(values))
        self.assertEqual(image.bgr.dtype, np.uint8)
        self.assertEqual(int(image.bgr[0, 0, 0]), 255)
        self.assertEqual(int(image.bgr[0, 1, 0]), 128)
        self.assertEqual(int(image.bgr[1, 1, 0]), 0)

    def test_cmyk_jpeg_is_converted_to_rgb(self):
        image = f.decode(f.cmyk_jpeg_bytes())
        self.assertEqual(image.bgr.shape, (16, 16, 3))
        self.assertIsNone(image.alpha)

    def test_one_pixel_image(self):
        image = f.decode(f.png_bytes(f.solid_rgb((1, 2, 3), 1, 1)))
        self.assertEqual((image.width, image.height), (1, 1))

    def test_mpo_phone_jpeg_is_treated_as_jpeg(self):
        buffer = io.BytesIO()
        try:
            Image.fromarray(f.gradient_rgb(), "RGB").save(buffer, "MPO")
        except Exception:
            self.skipTest("this Pillow build cannot write MPO files")
        image = f.decode(buffer.getvalue())
        self.assertEqual(image.source.format, "JPEG")


class DecodeExifOrientationTests(unittest.TestCase):
    def test_orientation_6_rotates_the_picture_upright(self):
        rgb = f.gradient_rgb(40, 20)
        image = f.decode(f.png_with_orientation_bytes(rgb, 6))
        self.assertEqual((image.width, image.height), (20, 40))
        self.assertTrue(np.array_equal(image.bgr, np.rot90(rgb[..., ::-1], k=-1)))  # 90 degrees clockwise

    def test_orientation_3_rotates_180(self):
        rgb = f.gradient_rgb(40, 20)
        image = f.decode(f.png_with_orientation_bytes(rgb, 3))
        self.assertTrue(np.array_equal(image.bgr, np.rot90(rgb[..., ::-1], k=2)))

    def test_orientation_1_changes_nothing(self):
        rgb = f.gradient_rgb(40, 20)
        image = f.decode(f.png_with_orientation_bytes(rgb, 1))
        self.assertTrue(np.array_equal(image.bgr, rgb[..., ::-1]))

    def test_jpeg_phone_photo_dimensions_are_swapped(self):
        image = f.decode(f.jpeg_with_orientation_bytes(f.gradient_rgb(40, 20), 6))
        self.assertEqual((image.width, image.height), (20, 40))


class DecodeRejectionTests(unittest.TestCase):
    def test_empty_file(self):
        with self.assertRaises(InvalidImageError) as caught:
            f.decode(b"")
        self.assertEqual(caught.exception.status_code, 400)

    def test_text_is_not_an_image(self):
        with self.assertRaises(InvalidImageError):
            f.decode(b"this is definitely not a picture")

    def test_text_renamed_png_is_still_rejected(self):
        with self.assertRaises(InvalidImageError):
            f.decode(b"\x89PNG but not really")

    def test_truncated_png(self):
        with self.assertRaises(InvalidImageError):
            f.decode(f.truncated_png_bytes())

    def test_gif_is_unsupported(self):
        with self.assertRaises(UnsupportedFormatError) as caught:
            f.decode(f.gif_bytes())
        self.assertEqual(caught.exception.status_code, 415)

    def test_bmp_is_unsupported(self):
        with self.assertRaises(UnsupportedFormatError):
            f.decode(f.bmp_bytes())

    def test_file_over_the_size_limit(self):
        data = f.png_bytes(f.gradient_rgb())
        with self.assertRaises(FileTooLargeError) as caught:
            f.decode(data, Settings(max_upload_bytes=len(data) - 1))
        self.assertEqual(caught.exception.status_code, 413)

    def test_file_exactly_at_the_limit_is_accepted(self):
        data = f.png_bytes(f.gradient_rgb())
        f.decode(data, Settings(max_upload_bytes=len(data)))

    def test_image_over_the_pixel_limit(self):
        with self.assertRaises(ImageTooLargeError):
            f.decode(f.png_bytes(f.gradient_rgb(64, 48)), Settings(max_pixels=3000))  # 64*48 = 3072

    def test_image_exactly_at_the_pixel_limit_is_accepted(self):
        f.decode(f.png_bytes(f.gradient_rgb(64, 48)), Settings(max_pixels=3072))


class ReadLimitedTests(unittest.TestCase):
    def test_reads_everything_under_the_limit(self):
        self.assertEqual(read_limited(io.BytesIO(b"abcdef"), 10, chunk_size=2), b"abcdef")

    def test_exactly_at_the_limit_is_accepted(self):
        self.assertEqual(read_limited(io.BytesIO(b"abcdef"), 6, chunk_size=4), b"abcdef")

    def test_over_the_limit_stops_early(self):
        class Endless:
            reads = 0

            def read(self, size):
                Endless.reads += 1
                return b"x" * size

        with self.assertRaises(FileTooLargeError):
            read_limited(Endless(), 100, chunk_size=40)
        self.assertLess(Endless.reads, 10)  # it did not keep reading forever


class ImageDataTests(unittest.TestCase):
    def test_wrong_shapes_are_refused(self):
        with self.assertRaises(ValueError):
            ImageData(bgr=np.zeros((4, 4), np.uint8))
        with self.assertRaises(ValueError):
            ImageData(bgr=np.zeros((4, 4, 3), np.float32))
        with self.assertRaises(ValueError):
            ImageData(bgr=np.zeros((4, 4, 3), np.uint8), alpha=np.zeros((3, 4), np.uint8))

    def test_replace_does_not_modify_the_original(self):
        image = f.make_image(f.gradient_rgb())
        other = image.replace(alpha=np.full((48, 64), 9, np.uint8))
        self.assertIsNone(image.alpha)
        self.assertTrue(other.has_alpha)


class EncodeTests(unittest.TestCase):
    def test_png_round_trip_with_transparency_is_exact(self):
        rgba = f.red_square_on_transparent()
        rgba[1, 1] = (5, 6, 7, 128)
        image = f.make_image_from_rgba(rgba)
        data = encode_image(image, "png")
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        back = f.decode(data)
        self.assertTrue(np.array_equal(back.alpha, image.alpha))
        visible = image.alpha > 0
        self.assertTrue(np.array_equal(back.bgr[visible], image.bgr[visible]))

    def test_opaque_png_has_no_alpha_channel(self):
        data = encode_image(f.make_image(f.gradient_rgb()), "png")
        self.assertIsNone(f.decode(data).alpha)

    def test_jpeg_starts_with_jpeg_signature(self):
        data = encode_image(f.make_image(f.gradient_rgb()), "jpeg", 90)
        self.assertEqual(data[:2], b"\xff\xd8")
        self.assertEqual(f.decode(data).source.format, "JPEG")

    def test_jpeg_paints_transparent_areas_white(self):
        rgba = np.zeros((16, 16, 4), np.uint8)  # fully transparent black
        white = composite_on_white(f.make_image_from_rgba(rgba))
        self.assertTrue(np.all(white == 255))

    def test_jpeg_blends_half_transparent_pixels_with_white(self):
        rgba = np.zeros((4, 4, 4), np.uint8)
        rgba[...] = (255, 0, 0, 128)  # half-transparent red
        blended = composite_on_white(f.make_image_from_rgba(rgba))[0, 0].tolist()  # BGR
        self.assertEqual(blended[2], 255)
        self.assertTrue(125 <= blended[0] <= 130 and 125 <= blended[1] <= 130)

    def test_higher_jpeg_quality_gives_bigger_files(self):
        noise = np.random.default_rng(3).integers(0, 256, (64, 64, 3), dtype=np.uint8)
        image = f.make_image(noise)
        self.assertGreater(len(encode_image(image, "jpeg", 95)), len(encode_image(image, "jpeg", 20)))

    def test_bad_format_or_quality(self):
        image = f.make_image(f.gradient_rgb())
        with self.assertRaises(InvalidParameterError):
            encode_image(image, "gif")
        for quality in (0, 101):
            with self.subTest(quality=quality), self.assertRaises(InvalidParameterError):
                encode_image(image, "jpeg", quality)


if __name__ == "__main__":
    unittest.main()
