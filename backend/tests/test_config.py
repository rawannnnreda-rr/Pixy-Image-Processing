"""Settings and CORS configuration."""

import unittest

from app.config import DEFAULT_CORS_ORIGINS, ConfigError, Settings, parse_origin
from app.errors import FileTooLargeError, InvalidParameterError, error_payload


class DefaultSettingsTests(unittest.TestCase):
    def test_default_origins_are_the_four_required_ones(self):
        settings = Settings.from_env({})
        self.assertEqual(
            settings.cors_origins,
            (
                "http://localhost:5173",
                "http://localhost:5175",
                "http://127.0.0.1:5173",
                "http://127.0.0.1:5175",
            ),
        )
        self.assertEqual(settings.cors_origins, DEFAULT_CORS_ORIGINS)

    def test_default_environment_and_limits(self):
        settings = Settings.from_env({})
        self.assertEqual(settings.environment, "development")
        self.assertFalse(settings.is_production)
        self.assertEqual(settings.max_upload_bytes, 100 * 1024 * 1024)
        self.assertEqual(settings.max_pixels, 40_000_000)
        self.assertEqual(settings.max_output_side, 8000)

    def test_blank_origins_variable_means_defaults_in_development(self):
        self.assertEqual(Settings.from_env({"PIXY_CORS_ORIGINS": "   "}).cors_origins, DEFAULT_CORS_ORIGINS)


class CorsOriginParsingTests(unittest.TestCase):
    def origins(self, value, env="development"):
        return Settings.from_env({"PIXY_CORS_ORIGINS": value, "PIXY_ENV": env}).cors_origins

    def test_comma_separated_and_trimmed(self):
        self.assertEqual(
            self.origins(" http://localhost:3000 ,  https://pixy.example.com "),
            ("http://localhost:3000", "https://pixy.example.com"),
        )

    def test_empty_items_are_ignored(self):
        self.assertEqual(self.origins("http://a.com,, ,http://b.com:8080"), ("http://a.com", "http://b.com:8080"))

    def test_duplicates_are_removed_keeping_order(self):
        self.assertEqual(self.origins("http://a.com, http://b.com, http://a.com/"), ("http://a.com", "http://b.com"))

    def test_trailing_slash_and_case_are_normalised(self):
        self.assertEqual(parse_origin("HTTP://LocalHost:5173/"), "http://localhost:5173")

    def test_ipv6_origin(self):
        self.assertEqual(parse_origin("http://[::1]:5173"), "http://[::1]:5173")

    def test_only_commas_is_an_error(self):
        with self.assertRaises(ConfigError):
            self.origins(" , , ")

    def test_invalid_origins_are_rejected(self):
        bad = [
            "localhost:5173",  # no http://
            "ftp://example.com",
            "http://",
            "http://example.com/some/path",
            "http://example.com?x=1",
            "http://example.com:notaport",
            "http://user:secret@example.com",
            "http://exa mple.com",
        ]
        for value in bad:
            with self.subTest(value=value), self.assertRaises(ConfigError):
                self.origins(value)

    def test_error_message_names_the_bad_origin(self):
        with self.assertRaises(ConfigError) as caught:
            self.origins("http://good.com, localhost:5173")
        self.assertIn("localhost:5173", str(caught.exception))


class WildcardAndProductionTests(unittest.TestCase):
    def test_wildcard_is_allowed_in_development_only_when_explicit(self):
        settings = Settings.from_env({"PIXY_CORS_ORIGINS": "*"})
        self.assertEqual(settings.cors_origins, ("*",))

    def test_wildcard_is_refused_in_production(self):
        with self.assertRaises(ConfigError) as caught:
            Settings.from_env({"PIXY_ENV": "production", "PIXY_CORS_ORIGINS": "*"})
        self.assertIn("production", str(caught.exception))

    def test_wildcard_hidden_in_a_list_is_refused_in_production(self):
        with self.assertRaises(ConfigError):
            Settings.from_env({"PIXY_ENV": "production", "PIXY_CORS_ORIGINS": "https://a.com, *"})

    def test_wildcard_cannot_be_mixed_with_origins(self):
        with self.assertRaises(ConfigError):
            Settings.from_env({"PIXY_CORS_ORIGINS": "*, http://a.com"})

    def test_production_requires_explicit_origins(self):
        with self.assertRaises(ConfigError):
            Settings.from_env({"PIXY_ENV": "production"})
        with self.assertRaises(ConfigError):
            Settings.from_env({"PIXY_ENV": "production", "PIXY_CORS_ORIGINS": "  "})

    def test_production_with_origins_works(self):
        settings = Settings.from_env({"PIXY_ENV": "Production", "PIXY_CORS_ORIGINS": "https://pixy.example.com"})
        self.assertTrue(settings.is_production)
        self.assertEqual(settings.cors_origins, ("https://pixy.example.com",))

    def test_unknown_environment_is_refused(self):
        with self.assertRaises(ConfigError):
            Settings.from_env({"PIXY_ENV": "staging"})


class LimitSettingsTests(unittest.TestCase):
    def test_upload_limit_in_megabytes(self):
        self.assertEqual(Settings.from_env({"PIXY_MAX_UPLOAD_MB": "5"}).max_upload_bytes, 5 * 1024 * 1024)

    def test_pixel_limit_accepts_underscores(self):
        self.assertEqual(Settings.from_env({"PIXY_MAX_PIXELS": "20_000_000"}).max_pixels, 20_000_000)

    def test_bad_numbers_are_refused(self):
        for name, value in [
            ("PIXY_MAX_UPLOAD_MB", "abc"),
            ("PIXY_MAX_UPLOAD_MB", "0"),
            ("PIXY_MAX_UPLOAD_MB", "1000"),  # above the 500 MB ceiling
            ("PIXY_MAX_PIXELS", "5"),
            ("PIXY_MAX_OUTPUT_SIDE", "-1"),
            ("PIXY_MAX_OUTPUT_SIDE", "1.5"),
        ]:
            with self.subTest(name=name, value=value), self.assertRaises(ConfigError):
                Settings.from_env({name: value})


class ErrorPayloadTests(unittest.TestCase):
    def test_payload_has_detail_and_code(self):
        payload = error_payload(FileTooLargeError("Too big"))
        self.assertEqual(payload, {"detail": "Too big", "code": "file_too_large"})

    def test_status_codes(self):
        self.assertEqual(FileTooLargeError().status_code, 413)
        self.assertEqual(InvalidParameterError().status_code, 422)

    def test_errors_list_is_included_when_given(self):
        payload = error_payload(InvalidParameterError("x", errors=[{"field": "a", "message": "b"}]))
        self.assertEqual(payload["errors"], [{"field": "a", "message": "b"}])


if __name__ == "__main__":
    unittest.main()
