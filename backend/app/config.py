"""
Pixy settings
=============

All limits and the CORS configuration live here, in ONE place.

Settings are read from environment variables, so you can change them without
editing code (this is also how a deployed server is configured):

    PIXY_ENV              development (default) or production
    PIXY_CORS_ORIGINS     comma-separated list of allowed browser origins
    PIXY_MAX_UPLOAD_MB    biggest accepted upload, in megabytes      (default 100)
    PIXY_MAX_PIXELS       biggest accepted image, width x height     (default 40,000,000)
    PIXY_MAX_OUTPUT_SIDE  longest side an operation may produce      (default 8000)
"""

import os
from collections.abc import Mapping
from dataclasses import dataclass
from functools import lru_cache
from urllib.parse import urlsplit

ENV_DEVELOPMENT = "development"
ENV_PRODUCTION = "production"
VALID_ENVIRONMENTS = (ENV_DEVELOPMENT, ENV_PRODUCTION)

# Where the React dev server (Vite) normally runs. Port 5173 is Vite's default,
# 5175 is used when other Vite servers are already running.
DEFAULT_CORS_ORIGINS = (
    "http://localhost:5173",
    "http://localhost:5175",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:5175",
)

# Why the upload limit is 100 MB: Pixy keeps no image on the server, so every editing step
# uploads the current PNG working copy. A PNG copy of a photo is 5-7x bigger than the JPEG it
# came from (an 8 MP photo: 2.3 MB JPEG -> 16 MB PNG), so a small limit would block the
# second edit. Memory use is bounded by max_pixels instead.
INPUT_FORMATS = ("png", "jpeg", "webp")
OUTPUT_FORMATS = ("png", "jpeg")

MEGABYTE = 1024 * 1024


class ConfigError(ValueError):
    """An environment variable has an invalid value. The server refuses to start."""


def parse_origin(raw):
    """Check ONE origin such as 'http://localhost:5173' and return it in normal form."""
    origin = raw.strip()
    if not origin:
        raise ConfigError("PIXY_CORS_ORIGINS contains an empty origin.")
    if any(ch.isspace() for ch in origin):
        raise ConfigError(f"Invalid CORS origin {raw!r}: it must not contain spaces.")

    origin = origin.rstrip("/")  # people often type a trailing slash by habit
    parts = urlsplit(origin)

    if parts.scheme.lower() not in ("http", "https"):
        raise ConfigError(f"Invalid CORS origin {raw!r}: it must start with http:// or https://")
    if not parts.hostname:
        raise ConfigError(f"Invalid CORS origin {raw!r}: the host name is missing.")
    if parts.path or parts.query or parts.fragment or parts.username or parts.password:
        raise ConfigError(
            f"Invalid CORS origin {raw!r}: use only scheme://host[:port] "
            "(no path, query string or login)."
        )
    try:
        port = parts.port
    except ValueError:
        raise ConfigError(f"Invalid CORS origin {raw!r}: the port is not a valid number.") from None

    host = parts.hostname.lower()
    if ":" in host:  # IPv6 address, e.g. [::1]
        host = f"[{host}]"
    netloc = host if port is None else f"{host}:{port}"
    return f"{parts.scheme.lower()}://{netloc}"


def parse_origins(raw, *, production):
    """Turn 'a, b ,c' into a tuple of checked origins. '*' is refused in production."""
    items = [piece.strip() for piece in raw.split(",")]
    items = [piece for piece in items if piece]
    if not items:
        raise ConfigError("PIXY_CORS_ORIGINS is set but contains no origins.")

    result = []
    for item in items:
        if item == "*":
            if production:
                raise ConfigError(
                    "PIXY_CORS_ORIGINS='*' (allow every website) is not allowed when "
                    "PIXY_ENV=production. List the exact origins instead."
                )
            normalized = "*"
        else:
            normalized = parse_origin(item)
        if normalized not in result:
            result.append(normalized)

    if "*" in result and len(result) > 1:
        raise ConfigError("PIXY_CORS_ORIGINS: '*' cannot be combined with other origins.")
    return tuple(result)


def _read_int(environ, name, default, minimum, maximum):
    raw = environ.get(name)
    if raw is None or not raw.strip():
        return default
    try:
        value = int(raw.strip().replace("_", ""))
    except ValueError:
        raise ConfigError(f"{name} must be a whole number, got {raw!r}.") from None
    if not minimum <= value <= maximum:
        raise ConfigError(f"{name} must be between {minimum} and {maximum}, got {value}.")
    return value


@dataclass(frozen=True)
class Settings:
    environment: str = ENV_DEVELOPMENT
    cors_origins: tuple[str, ...] = DEFAULT_CORS_ORIGINS
    max_upload_bytes: int = 100 * MEGABYTE
    max_pixels: int = 40_000_000
    max_output_side: int = 8000

    @property
    def is_production(self):
        return self.environment == ENV_PRODUCTION

    @classmethod
    def from_env(cls, environ: Mapping[str, str] | None = None) -> "Settings":
        environ = os.environ if environ is None else environ

        environment = (environ.get("PIXY_ENV") or ENV_DEVELOPMENT).strip().lower()
        if environment not in VALID_ENVIRONMENTS:
            raise ConfigError(f"PIXY_ENV must be 'development' or 'production', got {environment!r}.")
        production = environment == ENV_PRODUCTION

        raw_origins = environ.get("PIXY_CORS_ORIGINS")
        if raw_origins is None or not raw_origins.strip():
            if production:
                raise ConfigError(
                    "PIXY_CORS_ORIGINS must be set when PIXY_ENV=production "
                    "(comma-separated list of the websites allowed to use this API)."
                )
            origins = DEFAULT_CORS_ORIGINS
        else:
            origins = parse_origins(raw_origins, production=production)

        upload_mb = _read_int(environ, "PIXY_MAX_UPLOAD_MB", 100, 1, 500)
        return cls(
            environment=environment,
            cors_origins=origins,
            max_upload_bytes=upload_mb * MEGABYTE,
            max_pixels=_read_int(environ, "PIXY_MAX_PIXELS", 40_000_000, 10_000, 400_000_000),
            max_output_side=_read_int(environ, "PIXY_MAX_OUTPUT_SIDE", 8000, 16, 20_000),
        )


@lru_cache(maxsize=1)
def get_settings():
    """The settings for the running app (read once, then cached)."""
    return Settings.from_env()
