"""
HTTP-level tests of the real FastAPI app.

They need FastAPI and Starlette's test client, which needs the package `httpx2`
(or the older `httpx`). If those are missing the tests are SKIPPED, not failed:

    pip install httpx2            (test tool only - not needed to run Pixy)
"""

import io
import unittest

import numpy as np
from PIL import Image

from app.config import DEFAULT_CORS_ORIGINS, Settings
from tests import factories as f

try:
    from fastapi.testclient import TestClient

    from app.main import create_app

    SKIP_REASON = None
except Exception as exc:  # fastapi / httpx2 not installed
    TestClient = None
    create_app = None
    SKIP_REASON = f"API tests need fastapi + httpx2 ({type(exc).__name__}: {str(exc)[:80]})"

ORIGIN = "http://localhost:5175"

# (url path, query parameters)
IMAGE_ENDPOINTS = [
    ("/api/v1/transform/resize", {"width": 30, "height": 20}),
    ("/api/v1/transform/resize", {"width": 100, "height": 100, "keep_aspect": "true"}),
    ("/api/v1/transform/rotate", {"angle": 90}),
    ("/api/v1/transform/rotate", {"angle": 33.5}),
    ("/api/v1/transform/rotate", {"angle": -45, "expand": "false"}),
    ("/api/v1/transform/flip", {"direction": "horizontal"}),
    ("/api/v1/transform/flip", {"direction": "vertical"}),
    ("/api/v1/transform/flip", {"direction": "both"}),
    ("/api/v1/transform/crop", {"x": 5, "y": 5, "width": 20, "height": 10}),
    ("/api/v1/adjust/brightness", {"value": 30}),
    ("/api/v1/adjust/contrast", {"value": -30}),
    ("/api/v1/adjust/saturation", {"value": 50}),
    ("/api/v1/adjust/grayscale", {}),
    ("/api/v1/filters/threshold", {}),
    ("/api/v1/filters/threshold", {"value": 90}),
    ("/api/v1/filters/gaussian-blur", {"kernel_size": 7}),
    ("/api/v1/filters/median-blur", {"kernel_size": 5}),
    ("/api/v1/filters/sharpen", {"amount": 1.5, "radius": 2}),
    ("/api/v1/filters/edges", {"method": "canny", "low": 50, "high": 150}),
    ("/api/v1/filters/edges", {"method": "sobel"}),
    ("/api/v1/filters/edges", {"method": "laplacian"}),
    ("/api/v1/export", {}),
]


@unittest.skipIf(SKIP_REASON, SKIP_REASON or "")
class ApiTestCase(unittest.TestCase):
    settings = Settings()

    def setUp(self):
        self.client = TestClient(create_app(self.settings))
        self.png = f.png_bytes(f.gradient_rgb(64, 48))
        self.rgba_png = f.rgba_png_bytes(f.red_square_on_transparent())

    def post(self, path, data=None, content_type="image/png", filename="test.png", headers=None, **params):
        data = self.png if data is None else data
        return self.client.post(path, files={"file": (filename, data, content_type)}, params=params, headers=headers)


class BasicEndpointTests(ApiTestCase):
    def test_legacy_home_message(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"message": "Multimedia Image Processing API is running!"})

    def test_health(self):
        body = self.client.get("/api/v1/health").json()
        self.assertEqual(body["status"], "ok")
        self.assertEqual(body["environment"], "development")

    def test_limits_match_the_settings(self):
        body = self.client.get("/api/v1/limits").json()
        self.assertEqual(body["max_upload_bytes"], 100 * 1024 * 1024)
        self.assertEqual(body["max_pixels"], 40_000_000)
        self.assertEqual(body["input_formats"], ["png", "jpeg", "webp"])
        self.assertEqual(body["output_formats"], ["png", "jpeg"])

    def test_openapi_documents_every_endpoint(self):
        response = self.client.get("/openapi.json")
        self.assertEqual(response.status_code, 200)
        paths = set(response.json()["paths"])
        expected = {path for path, _ in IMAGE_ENDPOINTS} | {
            "/api/v1/health",
            "/api/v1/limits",
            "/api/v1/analysis/info",
            "/api/v1/analysis/histogram",
            "/resize",
            "/rotate",
            "/grayscale",
            "/threshold",
            "/rgb",
            "/",
        }
        self.assertEqual(expected - paths, set())

    def test_swagger_page_loads(self):
        self.assertEqual(self.client.get("/docs").status_code, 200)


class ImageEndpointTests(ApiTestCase):
    def test_every_endpoint_returns_a_valid_png_with_headers(self):
        for path, params in IMAGE_ENDPOINTS:
            for label, data in (("opaque", self.png), ("transparent", self.rgba_png)):
                with self.subTest(path=path, params=params, image=label):
                    response = self.post(path, data, **params)
                    self.assertEqual(response.status_code, 200, response.text[:200])
                    self.assertEqual(response.headers["content-type"], "image/png")
                    picture = Image.open(io.BytesIO(response.content))
                    self.assertEqual(picture.format, "PNG")
                    self.assertEqual(str(picture.width), response.headers["x-image-width"])
                    self.assertEqual(str(picture.height), response.headers["x-image-height"])
                    self.assertEqual(response.headers["cache-control"], "no-store")

    def test_resize_gives_the_requested_size(self):
        response = self.post("/api/v1/transform/resize", width=30, height=20)
        self.assertEqual(f.decode(response.content).bgr.shape[:2], (20, 30))

    def test_transparency_survives(self):
        for path, params in [
            ("/api/v1/adjust/brightness", {"value": 40}),
            ("/api/v1/transform/flip", {"direction": "horizontal"}),
            ("/api/v1/filters/gaussian-blur", {"kernel_size": 5}),
            ("/api/v1/adjust/grayscale", {}),
        ]:
            with self.subTest(path=path):
                response = self.post(path, self.rgba_png, **params)
                self.assertEqual(response.headers["x-image-has-alpha"], "true")
                self.assertTrue(f.decode(response.content).has_alpha)

    def test_alpha_values_are_exactly_preserved_by_colour_operations(self):
        rgba = f.red_square_on_transparent()
        response = self.post("/api/v1/adjust/contrast", f.rgba_png_bytes(rgba), value=25)
        self.assertTrue(np.array_equal(f.decode(response.content).alpha, rgba[..., 3]))

    def test_colours_are_not_swapped(self):
        red = f.png_bytes(f.solid_rgb((255, 0, 0), 8, 8))
        response = self.post("/api/v1/export", red)
        picture = Image.open(io.BytesIO(response.content)).convert("RGB")
        self.assertEqual(picture.getpixel((0, 0)), (255, 0, 0))

    def test_jpeg_output(self):
        response = self.post("/api/v1/export", self.rgba_png, format="jpeg", quality=70)
        self.assertEqual(response.headers["content-type"], "image/jpeg")
        self.assertEqual(response.headers["x-image-has-alpha"], "false")
        self.assertEqual(response.content[:2], b"\xff\xd8")
        self.assertTrue(response.headers["content-disposition"].startswith("attachment"))

    def test_jpeg_and_webp_inputs_are_accepted(self):
        for label, data, content_type in [
            ("jpeg", f.jpeg_bytes(f.gradient_rgb()), "image/jpeg"),
            ("webp", f.webp_bytes(f.gradient_rgb()), "image/webp"),
        ]:
            with self.subTest(label=label):
                response = self.post("/api/v1/adjust/grayscale", data, content_type=content_type)
                self.assertEqual(response.status_code, 200)


class AnalysisEndpointTests(ApiTestCase):
    def test_info(self):
        body = self.post("/api/v1/analysis/info", self.rgba_png).json()
        self.assertEqual((body["width"], body["height"]), (40, 40))
        self.assertEqual(body["format"], "PNG")
        self.assertTrue(body["has_alpha"] and body["has_transparent_pixels"])
        self.assertEqual(body["average_color"]["hex"], "#ff0000")

    def test_histogram(self):
        body = self.post("/api/v1/analysis/histogram", self.rgba_png).json()
        self.assertEqual(body["bins"], 256)
        self.assertEqual(body["pixel_count"], 400)
        self.assertEqual(body["channels"]["red"][255], 400)
        self.assertEqual(len(body["channels"]["luminance"]), 256)


class ErrorTests(ApiTestCase):
    def assertError(self, response, status, code):
        self.assertEqual(response.status_code, status, response.text[:200])
        body = response.json()
        self.assertEqual(body["code"], code)
        self.assertIsInstance(body["detail"], str)
        self.assertTrue(body["detail"])

    def test_not_an_image(self):
        self.assertError(self.post("/api/v1/adjust/grayscale", b"hello world"), 400, "invalid_image")

    def test_text_file_pretending_to_be_a_png(self):
        self.assertError(self.post("/api/v1/adjust/grayscale", b"nope", filename="evil.png"), 400, "invalid_image")

    def test_truncated_image(self):
        self.assertError(self.post("/api/v1/adjust/grayscale", f.truncated_png_bytes()), 400, "invalid_image")

    def test_empty_upload(self):
        response = self.post("/api/v1/adjust/grayscale", b"")
        self.assertIn(response.status_code, (400, 422))
        self.assertIn("code", response.json())

    def test_unsupported_format(self):
        self.assertError(self.post("/api/v1/adjust/grayscale", f.gif_bytes(), content_type="image/gif"), 415, "unsupported_format")

    def test_missing_file(self):
        response = self.client.post("/api/v1/adjust/grayscale")
        self.assertError(response, 422, "invalid_parameter")
        self.assertEqual(response.json()["errors"][0]["field"], "file")

    def test_missing_and_invalid_options(self):
        cases = [
            ("/api/v1/transform/resize", {"width": 10}),  # height missing
            ("/api/v1/transform/resize", {"width": 0, "height": 10}),
            ("/api/v1/transform/resize", {"width": "abc", "height": 10}),
            ("/api/v1/transform/flip", {"direction": "diagonal"}),
            ("/api/v1/adjust/brightness", {"value": 101}),
            ("/api/v1/adjust/brightness", {}),
            ("/api/v1/filters/threshold", {"value": 256}),
            ("/api/v1/filters/edges", {"method": "prewitt"}),
            ("/api/v1/export", {"format": "gif"}),
            ("/api/v1/export", {"format": "jpeg", "quality": 0}),
        ]
        for path, params in cases:
            with self.subTest(path=path, params=params):
                self.assertError(self.post(path, **params), 422, "invalid_parameter")

    def test_rules_only_the_service_can_check(self):
        cases = [
            ("/api/v1/filters/gaussian-blur", {"kernel_size": 4}),  # must be odd
            ("/api/v1/filters/median-blur", {"kernel_size": 6}),
            ("/api/v1/filters/edges", {"method": "canny", "low": 200, "high": 100}),
            ("/api/v1/transform/crop", {"x": 60, "y": 0, "width": 10, "height": 10}),  # outside the 64x48 image
            ("/api/v1/transform/resize", {"width": 20000, "height": 10}),  # over the output limit
        ]
        for path, params in cases:
            with self.subTest(path=path, params=params):
                self.assertError(self.post(path, **params), 422, "invalid_parameter")

    def test_unknown_url_and_wrong_method_are_json_too(self):
        self.assertError(self.client.get("/nowhere"), 404, "not_found")
        self.assertError(self.client.get("/api/v1/transform/resize"), 405, "method_not_allowed")

    def test_file_over_the_upload_limit(self):
        app = TestClient(create_app(Settings(max_upload_bytes=2000)))
        big = f.png_bytes(np.random.default_rng(1).integers(0, 256, (60, 60, 3), dtype=np.uint8))
        self.assertGreater(len(big), 2000)
        response = app.post("/api/v1/adjust/grayscale", files={"file": ("a.png", big, "image/png")})
        self.assertError(response, 413, "file_too_large")

    def test_huge_request_is_stopped_early_and_still_readable_by_the_browser(self):
        app = TestClient(create_app(Settings(max_upload_bytes=2000)))
        response = app.post(
            "/api/v1/adjust/grayscale",
            files={"file": ("a.png", b"0" * (2 * 1024 * 1024), "image/png")},
            headers={"Origin": ORIGIN},
        )
        self.assertEqual(response.status_code, 413)
        self.assertEqual(response.headers.get("access-control-allow-origin"), ORIGIN)  # CORS wraps the limiter

    def test_image_over_the_pixel_limit(self):
        app = TestClient(create_app(Settings(max_pixels=1000)))
        response = app.post("/api/v1/adjust/grayscale", files={"file": ("a.png", self.png, "image/png")})
        self.assertError(response, 413, "image_too_large")


class CorsTests(ApiTestCase):
    def preflight(self, origin, client=None):
        return (client or self.client).options(
            "/api/v1/transform/resize",
            headers={"Origin": origin, "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"},
        )

    def test_all_four_default_origins_are_allowed(self):
        self.assertEqual(len(DEFAULT_CORS_ORIGINS), 4)
        for origin in DEFAULT_CORS_ORIGINS:
            with self.subTest(origin=origin):
                response = self.preflight(origin)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.headers["access-control-allow-origin"], origin)

    def test_other_websites_are_refused(self):
        for origin in ("http://evil.example", "http://localhost:3000", "https://localhost:5173"):
            with self.subTest(origin=origin):
                response = self.preflight(origin)
                self.assertNotIn("access-control-allow-origin", response.headers)

    def test_no_wildcard_and_no_credentials_by_default(self):
        response = self.preflight(ORIGIN)
        self.assertNotEqual(response.headers["access-control-allow-origin"], "*")
        self.assertNotIn("access-control-allow-credentials", response.headers)

    def test_real_responses_carry_cors_headers_and_expose_the_image_headers(self):
        response = self.post("/api/v1/adjust/grayscale", headers={"Origin": ORIGIN})
        self.assertEqual(response.headers["access-control-allow-origin"], ORIGIN)
        exposed = response.headers["access-control-expose-headers"].lower()
        for name in ("x-image-width", "x-image-height", "x-image-has-alpha", "content-disposition"):
            self.assertIn(name, exposed)

    def test_error_responses_carry_cors_headers_too(self):
        response = self.post("/api/v1/adjust/grayscale", b"junk", headers={"Origin": ORIGIN})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.headers["access-control-allow-origin"], ORIGIN)

    def test_custom_origins_from_settings(self):
        client = TestClient(create_app(Settings(cors_origins=("https://pixy.example.com",))))
        self.assertEqual(self.preflight("https://pixy.example.com", client).status_code, 200)
        self.assertNotIn("access-control-allow-origin", self.preflight(ORIGIN, client).headers)


class LegacyEndpointTests(ApiTestCase):
    def test_resize_is_340_by_200(self):
        response = self.post("/resize")
        self.assertEqual((response.status_code, response.headers["content-type"]), (200, "image/png"))
        self.assertEqual(f.decode(response.content).bgr.shape[:2], (200, 340))

    def test_rotate_is_90_counterclockwise(self):
        picture = f.decode(self.post("/rotate").content)
        self.assertEqual(picture.bgr.shape[:2], (64, 48))
        self.assertTrue(np.array_equal(picture.bgr, np.rot90(f.decode(self.png).bgr, k=1)))

    def test_grayscale_threshold_and_rgb(self):
        for path in ("/grayscale", "/threshold", "/rgb"):
            with self.subTest(path=path):
                response = self.post(path)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(f.decode(response.content).bgr.shape[:2], (48, 64))

    def test_old_error_shape_still_has_detail(self):
        response = self.post("/resize", b"not an image")
        self.assertEqual(response.status_code, 400)
        self.assertIn("detail", response.json())

    def test_legacy_endpoints_now_keep_transparency(self):
        response = self.post("/rotate", self.rgba_png)
        self.assertTrue(f.decode(response.content).has_alpha)


if __name__ == "__main__":
    unittest.main()
