"""
Pixy - Step 0 environment check
================================

What this script does
---------------------
It checks that YOUR computer (Python 3.14.4 + the installed packages) can do
every image operation that Phase 2 plans to use. It only READS and PRINTS.
It never changes your project, your packages, or any file.

How to run (from the Pixy\\backend folder, with the virtual environment active):

    python scripts\\check_environment.py

Reading the result
------------------
    [PASS]  this works
    [FAIL]  something is wrong - copy the whole report and send it to me
    [WARN]  not an error, but worth knowing about
    [INFO]  a fact about your versions (used to write the right code)
"""

import sys

sys.dont_write_bytecode = True  # never create __pycache__ folders from this script

import importlib
import importlib.metadata as metadata
import io
import platform
import re
import warnings
from datetime import datetime
from pathlib import Path

PASS, FAIL, WARN, INFO = "PASS", "FAIL", "WARN", "INFO"
counts = {PASS: 0, FAIL: 0, WARN: 0, INFO: 0}


def report(status, message):
    counts[status] += 1
    print(f"[{status}] {message}")


def section(title):
    print()
    print(f"--- {title} ---")


def ensure(condition, message="check failed"):
    if not condition:
        raise AssertionError(message)


def check(name, func):
    """Run func(). It may return a short detail string. Any error becomes a FAIL."""
    try:
        detail = func()
    except Exception as exc:  # we want to report every kind of problem
        report(FAIL, f"{name}  ->  {type(exc).__name__}: {str(exc)[:140]}")
        return False
    report(PASS, name + (f"  ({detail})" if detail else ""))
    return True


def import_with_warnings(module_name):
    """Import a module and report any warning it prints (useful on a new Python)."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        module = importlib.import_module(module_name)
    for w in caught:
        report(WARN, f"importing {module_name} printed {w.category.__name__}: {str(w.message)[:100]}")
    return module


# ---------------------------------------------------------------------------
print("PIXY STEP 0 REPORT")
print(f"date: {datetime.now():%Y-%m-%d %H:%M:%S}")

# ---------------------------------------------------------------------------
section("1. Python")
v = sys.version_info
version_text = f"{v.major}.{v.minor}.{v.micro}"
if (v.major, v.minor, v.micro) == (3, 14, 4):
    report(PASS, f"Python {version_text} (required: 3.14.4)")
elif (v.major, v.minor) == (3, 14):
    report(WARN, f"Python {version_text} - Pixy targets 3.14.4")
else:
    report(FAIL, f"Python {version_text} - Pixy requires 3.14.4")
report(INFO, f"executable: {sys.executable}")
report(INFO, f"platform: {platform.platform()} / {platform.architecture()[0]}")
gil_enabled = sys._is_gil_enabled() if hasattr(sys, "_is_gil_enabled") else True
report(PASS if gil_enabled else WARN, "normal (GIL) Python build" if gil_enabled else "free-threaded Python build - not tested by Pixy")
in_venv = sys.prefix != sys.base_prefix
report(PASS if in_venv else WARN, "running inside a virtual environment" if in_venv else "NOT inside a virtual environment (activate venv first)")

# ---------------------------------------------------------------------------
section("2. Installed packages vs requirements.txt (nothing is installed or changed)")
requirements_path = Path(__file__).resolve().parent.parent / "requirements.txt"
try:
    requirements_text = requirements_path.read_text(encoding="utf-8")
    report(PASS, f"requirements.txt is readable as UTF-8 ({requirements_path.name})")
except Exception as exc:
    requirements_text = ""
    report(FAIL, f"cannot read requirements.txt as UTF-8: {exc}")

for raw_line in requirements_text.splitlines():
    line = raw_line.strip()
    if not line or line.startswith("#"):
        continue
    match = re.fullmatch(r"([A-Za-z0-9_.\-]+)==(\S+)", line)
    if not match:
        report(WARN, f"unexpected requirements line: {line!r}")
        continue
    name, wanted = match.groups()
    try:
        installed = metadata.version(name)
    except metadata.PackageNotFoundError:
        report(FAIL, f"{name} is NOT installed (requirements.txt wants {wanted})")
        continue
    if installed == wanted:
        report(PASS, f"{name} {installed}")
    else:
        report(FAIL, f"{name}: installed {installed}, requirements.txt says {wanted}")

for optional in ("pytest", "httpx2", "httpx"):
    try:
        report(INFO, f"test tool {optional} is installed: {metadata.version(optional)}")
    except metadata.PackageNotFoundError:
        report(INFO, f"test tool {optional} is not installed (expected before the dry-run step)")

# ---------------------------------------------------------------------------
section("3. Importing the libraries")
np = cv2 = Image = ImageOps = pil_features = None
check("import numpy", lambda: setattr(sys.modules[__name__], "np", import_with_warnings("numpy")) or f"numpy {np.__version__}")
check("import cv2 (OpenCV)", lambda: setattr(sys.modules[__name__], "cv2", import_with_warnings("cv2")) or f"OpenCV {cv2.__version__}")


def _import_pillow():
    global Image, ImageOps, pil_features
    import_with_warnings("PIL")
    from PIL import Image as _Image, ImageOps as _ImageOps, features as _features

    Image, ImageOps, pil_features = _Image, _ImageOps, _features
    return f"Pillow {Image.__version__}"


check("import Pillow", _import_pillow)
fastapi_ok = check("import fastapi", lambda: import_with_warnings("fastapi") and "ok")
check("import starlette", lambda: import_with_warnings("starlette") and "ok")
check("import pydantic", lambda: import_with_warnings("pydantic") and "ok")
check("import uvicorn", lambda: import_with_warnings("uvicorn") and "ok")
check("import python_multipart (needed for file uploads)", lambda: import_with_warnings("python_multipart") and "ok")


def _starlette_parts():
    from starlette.middleware.cors import CORSMiddleware  # noqa: F401
    from starlette.middleware.body_limit import RequestBodyLimitMiddleware  # noqa: F401

    return "CORSMiddleware and RequestBodyLimitMiddleware exist"


check("Starlette has the middleware the plan uses", _starlette_parts)


def _fastapi_openapi_test():
    """Builds a tiny app and its API docs. Catches Python 3.14 type-hint problems early."""
    from typing import Annotated

    from fastapi import FastAPI, File, Query, UploadFile

    app = FastAPI()

    @app.post("/demo")
    def demo(file: Annotated[UploadFile, File()], value: Annotated[int, Query(ge=-100, le=100)] = 0):
        return {"value": value}

    schema = app.openapi()
    ensure("/demo" in schema["paths"], "route missing from OpenAPI schema")
    return "UploadFile + Query(ge/le) + OpenAPI generation work"


if fastapi_ok:
    check("FastAPI builds API docs for an upload endpoint (Python 3.14 type-hint test)", _fastapi_openapi_test)
else:
    report(INFO, "skipped the FastAPI docs test because fastapi could not be imported")

# ---------------------------------------------------------------------------
if np is not None and cv2 is not None:
    section("4. OpenCV: every function the plan uses, on YOUR version")

    bgra = np.zeros((60, 80, 4), np.uint8)
    bgra[..., :3] = (10, 20, 200)
    bgra[..., 3] = 255
    bgra[:, 40:, 3] = 0  # right half transparent
    bgr = np.ascontiguousarray(bgra[..., :3])

    check("resize keeps 4 channels", lambda: ensure(cv2.resize(bgra, (40, 30), interpolation=cv2.INTER_AREA).shape == (30, 40, 4)))
    check("flip equals NumPy flip (4 channels)", lambda: ensure(np.array_equal(cv2.flip(bgra, 1), np.fliplr(bgra))))
    check("rotate 90 clockwise equals np.rot90 (4 channels)", lambda: ensure(np.array_equal(cv2.rotate(bgra, cv2.ROTATE_90_CLOCKWISE), np.rot90(bgra, k=-1))))

    def _rotate_any_angle():
        h, w = bgra.shape[:2]
        m = cv2.getRotationMatrix2D((w / 2, h / 2), 30, 1.0)
        cos, sin = abs(m[0, 0]), abs(m[0, 1])
        new_w, new_h = int(h * sin + w * cos), int(h * cos + w * sin)
        m[0, 2] += new_w / 2 - w / 2
        m[1, 2] += new_h / 2 - h / 2
        out = cv2.warpAffine(bgra, m, (new_w, new_h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
        ensure(out.shape == (new_h, new_w, 4), "wrong output shape")
        ensure(out[0, 0, 3] == 0, "corner should be transparent")
        return f"30 degrees -> {new_w}x{new_h}, corners transparent"

    check("rotate any angle with transparent corners (warpAffine)", _rotate_any_angle)
    check("GaussianBlur with the biggest planned kernel (99)", lambda: ensure(cv2.GaussianBlur(bgra, (99, 99), 0).shape == bgra.shape))
    check("medianBlur with the biggest planned kernel (31)", lambda: ensure(cv2.medianBlur(bgra, 31).shape == bgra.shape))

    def _hsv_round_trip():
        rng = np.random.default_rng(0)
        sample = rng.integers(0, 256, (20, 20, 3), dtype=np.uint8)
        back = cv2.cvtColor(cv2.cvtColor(sample, cv2.COLOR_BGR2HSV), cv2.COLOR_HSV2BGR)
        worst = int(np.abs(back.astype(int) - sample.astype(int)).max())
        ensure(worst <= 6, f"round trip drifted by {worst}")
        return f"BGR->HSV->BGR max difference {worst}"

    check("HSV conversion round trip (for saturation)", _hsv_round_trip)
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    check("Canny edge detection", lambda: ensure(cv2.Canny(gray, 100, 200).shape == gray.shape))
    check("Sobel gradient", lambda: ensure(cv2.Sobel(gray, cv2.CV_16S, 1, 0).shape == gray.shape))
    check("Laplacian", lambda: ensure(cv2.Laplacian(gray, cv2.CV_16S).shape == gray.shape))

    def _addweighted_saturates():
        a = np.full((2, 2, 3), 200, np.uint8)
        out = cv2.addWeighted(a, 2.0, np.zeros_like(a), 0.0, 0)
        ensure(int(out.min()) == 255, f"expected 255, got {int(out.min())}")
        return "200 * 2.0 -> 255 (clipped, no wrap-around; used for sharpening)"

    check("addWeighted clips instead of wrapping", _addweighted_saturates)

    def _lut_brightness():
        x = np.array([[10, 200]], np.uint8)
        lut = np.clip(np.arange(256) - 50, 0, 255).astype(np.uint8)
        out = cv2.LUT(x, lut).tolist()
        ensure(out == [[0, 150]], f"got {out}")
        return "brightness -50 on [10, 200] -> [0, 150]"

    check("lookup table (LUT) brightness", _lut_brightness)

    def _hist_mask():
        img = np.zeros((4, 4, 3), np.uint8)
        mask = np.zeros((4, 4), np.uint8)
        mask[:2, :] = 255
        counts_ = cv2.calcHist([img], [0], mask, [256], [0, 256])
        ensure(int(counts_.sum()) == 8, "mask not respected")
        return "256 bins, mask respected"

    check("histogram with a mask (to skip transparent pixels)", _hist_mask)

    def _png_roundtrip():
        ok, buf = cv2.imencode(".png", bgra, [cv2.IMWRITE_PNG_COMPRESSION, 3])
        ensure(ok, "imencode failed")
        back = cv2.imdecode(buf, cv2.IMREAD_UNCHANGED)
        ensure(np.array_equal(back, bgra), "PNG round trip changed pixels or alpha")
        return "pixels and alpha identical after encode+decode"

    check("PNG round trip keeps transparency exactly", _png_roundtrip)

    def _jpeg_roundtrip():
        ok, buf = cv2.imencode(".jpg", bgr, [cv2.IMWRITE_JPEG_QUALITY, 92])
        ensure(ok, "imencode failed")
        back = cv2.imdecode(buf, cv2.IMREAD_COLOR)
        ensure(back.shape == bgr.shape, "shape changed")
        return f"{len(buf)} bytes at quality 92"

    check("JPEG encode/decode with quality setting", _jpeg_roundtrip)

    report(INFO, "cvtColor on a 4-channel image returns {} channels -> alpha is silently dropped, so Pixy splits alpha off first".format(cv2.cvtColor(bgra, cv2.COLOR_BGR2HSV).shape[2]))
    trap = cv2.convertScaleAbs(np.array([[10, 200]], np.uint8), alpha=1, beta=-50).tolist()
    report(INFO, f"convertScaleAbs brightness -50 on [10, 200] gives {trap} (a correct result would be [[0, 150]]) -> Pixy uses LUT instead")

# ---------------------------------------------------------------------------
if np is not None and Image is not None:
    section("5. Pillow: reading and validating uploads")

    def _save(img, fmt, **kwargs):
        buffer = io.BytesIO()
        img.save(buffer, fmt, **kwargs)
        return buffer.getvalue()

    codecs = {name: bool(pil_features.check(name)) for name in ("jpg", "zlib", "webp")}
    check("Pillow has JPEG, PNG(zlib) and WebP support", lambda: ensure(all(codecs.values()), f"missing: {[k for k, ok in codecs.items() if not ok]}") or str(codecs))

    def _lazy_size():
        data = _save(Image.new("RGBA", (80, 60)), "PNG")
        im = Image.open(io.BytesIO(data))
        ensure(im.size == (80, 60) and im.format == "PNG", "size/format not read from header")
        return f"{im.format} {im.size} {im.mode} read before loading pixels"

    check("read format and size from the file header (pixel-bomb protection)", _lazy_size)

    def _palette():
        pal = Image.new("P", (8, 8))
        pal.info["transparency"] = 0
        im = Image.open(io.BytesIO(_save(pal, "PNG", transparency=0)))
        ensure(im.mode == "P", f"mode was {im.mode}")
        ensure(np.asarray(im.convert("RGBA")).shape == (8, 8, 4))

    check("palette PNG with transparency converts to RGBA", _palette)

    def _gray_alpha():
        im = Image.open(io.BytesIO(_save(Image.new("LA", (8, 8), (100, 200)), "PNG")))
        ensure(np.asarray(im.convert("RGBA")).shape == (8, 8, 4))

    check("gray+alpha PNG converts to RGBA", _gray_alpha)

    def _sixteen_bit():
        ok, buf = cv2.imencode(".png", (np.arange(64, dtype=np.uint16).reshape(8, 8) * 1000)) if cv2 is not None else (False, None)
        ensure(ok, "could not create a 16-bit PNG")
        im = Image.open(io.BytesIO(buf.tobytes()))
        arr = np.asarray(im)
        return f"mode {im.mode}, array dtype {arr.dtype}"

    check("16-bit PNG can be opened (will be scaled to 8-bit)", _sixteen_bit)
    check("CMYK JPEG converts to RGB", lambda: ensure(np.asarray(Image.open(io.BytesIO(_save(Image.new("CMYK", (8, 8)), "JPEG"))).convert("RGB")).shape == (8, 8, 3)))

    def _exif():
        base = Image.fromarray(np.tile(np.arange(40, dtype=np.uint8), (20, 1)), "L").convert("RGB")  # 40 wide, 20 high
        exif = Image.Exif()
        exif[0x0112] = 6
        im = Image.open(io.BytesIO(_save(base, "JPEG", exif=exif)))
        fixed = ImageOps.exif_transpose(im)
        ensure(fixed.size == (20, 40), f"size after exif_transpose: {fixed.size}")
        return "phone-photo rotation applied: 40x20 -> 20x40"

    check("EXIF orientation fix (phone photos)", _exif)

    def _webp():
        data = _save(Image.new("RGBA", (16, 16), (255, 0, 0, 128)), "WEBP", lossless=True)
        im = Image.open(io.BytesIO(data))
        ensure(im.format == "WEBP" and im.convert("RGBA").getpixel((0, 0))[3] == 128, "WebP alpha lost")

    check("WebP with transparency can be read", _webp)

    def _garbage():
        try:
            Image.open(io.BytesIO(b"this is not an image"))
        except Image.UnidentifiedImageError:
            return "UnidentifiedImageError raised"
        raise AssertionError("garbage bytes were accepted")

    check("garbage bytes are rejected", _garbage)

    def _truncated():
        data = _save(Image.effect_noise((200, 200), 80).convert("RGB"), "PNG")
        try:
            Image.open(io.BytesIO(data[: len(data) // 2])).load()
        except Exception as exc:
            return f"{type(exc).__name__} raised"
        raise AssertionError("a half-downloaded PNG was accepted")

    check("truncated PNG is rejected", _truncated)
    check("decompression-bomb guard exists", lambda: ensure(isinstance(Image.MAX_IMAGE_PIXELS, int) and hasattr(Image, "DecompressionBombError")) or f"Pillow's own limit: {Image.MAX_IMAGE_PIXELS:,} pixels")

# ---------------------------------------------------------------------------
if np is not None and cv2 is not None and Image is not None:
    section("6. Colour order across libraries (the classic 'red turns blue' bug)")

    def _red_stays_red():
        rgb = np.asarray(Image.new("RGB", (4, 4), (255, 0, 0)))  # Pillow order: R, G, B
        bgr_ = np.ascontiguousarray(rgb[..., ::-1])  # OpenCV order: B, G, R
        ok, buf = cv2.imencode(".png", bgr_)
        ensure(ok, "encode failed")
        back = Image.open(io.BytesIO(buf.tobytes())).convert("RGB")
        ensure(back.getpixel((0, 0)) == (255, 0, 0), f"got {back.getpixel((0, 0))}")
        return "pure red in -> pure red out"

    check("opaque image: pure red stays red", _red_stays_red)

    def _red_with_alpha():
        rgba = np.asarray(Image.new("RGBA", (4, 4), (255, 0, 0, 128)))
        bgra_ = np.ascontiguousarray(rgba[..., [2, 1, 0, 3]])
        ok, buf = cv2.imencode(".png", bgra_)
        ensure(ok, "encode failed")
        back = Image.open(io.BytesIO(buf.tobytes())).convert("RGBA")
        ensure(back.getpixel((0, 0)) == (255, 0, 0, 128), f"got {back.getpixel((0, 0))}")
        return "red with 50% alpha stays red with 50% alpha"

    check("transparent image: colour AND alpha survive", _red_with_alpha)

# ---------------------------------------------------------------------------
if np is not None:
    section("7. NumPy facts that shape the code")
    report(INFO, f"numpy {np.__version__}")
    sample = np.array([250, 10], np.uint8)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        report(INFO, f"uint8 [250, 10] + 20 = {(sample + 20).tolist()} (wraps around, 250 -> 14): Pixy must clip instead")
    try:
        sample + 300
        report(INFO, "uint8 array + 300 did not raise")
    except OverflowError as exc:
        report(INFO, f"uint8 array + 300 raises OverflowError ({str(exc)[:50]})")

# ---------------------------------------------------------------------------
print()
print(f"SUMMARY: {counts[PASS]} passed, {counts[FAIL]} failed, {counts[WARN]} warnings, {counts[INFO]} info")
if counts[FAIL]:
    print("RESULT: NOT READY - please send me this whole report.")
else:
    print("RESULT: READY for Step 1 (still send me this report so I can read the INFO lines).")
sys.exit(1 if counts[FAIL] else 0)
