"""
Pixy - live smoke test
======================

Tests a RUNNING Pixy server over real HTTP, using only Python's standard library plus
Pillow (already installed for Pixy). Start the server first, then in another terminal:

    python scripts\\smoke_test.py
    python scripts\\smoke_test.py --base-url http://127.0.0.1:8000 --origin http://localhost:5175

It prints [PASS]/[FAIL] for every check and exits with code 1 if anything failed.
Add --skip-large to skip the oversized-upload check (it sends a body just over the limit).
"""

import sys

sys.dont_write_bytecode = True

import argparse
import http.client
import io
import json
import urllib.error
import urllib.parse
import urllib.request
import uuid

from PIL import Image

results = {"PASS": 0, "FAIL": 0}


def check(name, condition, detail=""):
    status = "PASS" if condition else "FAIL"
    results[status] += 1
    print(f"[{status}] {name}" + (f"  ({detail})" if detail and not condition else ""))
    return condition


def png(color=(200, 60, 90), size=(64, 48), alpha=None):
    mode = "RGBA" if alpha is not None else "RGB"
    image = Image.new(mode, size, (*color, alpha) if alpha is not None else color)
    if alpha is not None:  # a transparent border so transparency is really tested
        image.paste((0, 0, 0, 0), (0, 0, size[0], 6))
    buffer = io.BytesIO()
    image.save(buffer, "PNG")
    return buffer.getvalue()


def gif():
    buffer = io.BytesIO()
    Image.new("P", (8, 8)).save(buffer, "GIF")
    return buffer.getvalue()


def multipart(data, filename="test.png", content_type="image/png"):
    boundary = "----pixysmoke" + uuid.uuid4().hex
    head = (
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{filename}\"\r\n"
        f"Content-Type: {content_type}\r\n\r\n"
    ).encode()
    return head + data + f"\r\n--{boundary}--\r\n".encode(), f"multipart/form-data; boundary={boundary}"


class Server:
    def __init__(self, base_url, origin):
        self.base = base_url.rstrip("/")
        self.origin = origin

    def request(self, method, path, params=None, data=None, headers=None, **file_kwargs):
        url = self.base + path + ("?" + urllib.parse.urlencode(params) if params else "")
        headers = dict(headers or {})
        body = None
        if data is not None:
            body, headers["Content-Type"] = multipart(data, **file_kwargs)
        request = urllib.request.Request(url, data=body, headers=headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return response.status, {k.lower(): v for k, v in response.headers.items()}, response.read()
        except urllib.error.HTTPError as error:
            return error.code, {k.lower(): v for k, v in error.headers.items()}, error.read()

    def post(self, path, data, params=None, origin=None, **file_kwargs):
        headers = {"Origin": origin} if origin else {}
        return self.request("POST", path, params, data, headers, **file_kwargs)


def oversized_upload(server, size):
    """
    Sends a too-big body with http.client. The server may answer 413 and close the connection
    while we are still sending, so a 'broken pipe' while sending is fine: we still read the answer.
    """
    parsed = urllib.parse.urlsplit(server.base)
    body, content_type = multipart(b"0" * size)
    connection = http.client.HTTPConnection(parsed.hostname, parsed.port, timeout=120)
    connection.putrequest("POST", "/api/v1/adjust/grayscale")
    connection.putheader("Content-Type", content_type)
    connection.putheader("Content-Length", str(len(body)))
    connection.putheader("Origin", server.origin)
    connection.endheaders()
    try:
        connection.send(body)
    except (BrokenPipeError, ConnectionResetError):
        pass
    response = connection.getresponse()
    headers = {k.lower(): v for k, v in response.getheaders()}
    response.read()
    connection.close()
    return response.status, headers


def as_json(body):
    try:
        return json.loads(body)
    except ValueError:
        return {}


IMAGE_ENDPOINTS = [
    ("/api/v1/transform/resize", {"width": 30, "height": 20}),
    ("/api/v1/transform/rotate", {"angle": 90}),
    ("/api/v1/transform/rotate", {"angle": 33}),
    ("/api/v1/transform/flip", {"direction": "horizontal"}),
    ("/api/v1/transform/crop", {"x": 5, "y": 5, "width": 20, "height": 10}),
    ("/api/v1/adjust/brightness", {"value": 30}),
    ("/api/v1/adjust/contrast", {"value": -30}),
    ("/api/v1/adjust/saturation", {"value": 50}),
    ("/api/v1/adjust/grayscale", {}),
    ("/api/v1/filters/threshold", {"value": 100}),
    ("/api/v1/filters/gaussian-blur", {"kernel_size": 7}),
    ("/api/v1/filters/median-blur", {"kernel_size": 5}),
    ("/api/v1/filters/sharpen", {"amount": 1.5}),
    ("/api/v1/filters/edges", {"method": "canny"}),
    ("/api/v1/filters/edges", {"method": "sobel"}),
    ("/api/v1/filters/edges", {"method": "laplacian"}),
    ("/api/v1/export", {}),
]


def main():
    parser = argparse.ArgumentParser(description="Smoke-test a running Pixy server.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--origin", default="http://localhost:5175", help="browser origin used for the CORS checks")
    parser.add_argument("--skip-large", action="store_true", help="skip the oversized-upload check")
    args = parser.parse_args()
    server = Server(args.base_url, args.origin)

    print(f"Testing {server.base} (browser origin {server.origin})\n")

    try:
        status, _, body = server.request("GET", "/")
    except OSError as error:
        print(f"[FAIL] cannot reach the server at {server.base}: {error}")
        print("Start it first:  uvicorn main:app --reload")
        return 1
    check("GET / answers with the legacy message", status == 200 and "running" in as_json(body).get("message", ""))
    status, _, body = server.request("GET", "/api/v1/health")
    check("GET /api/v1/health", status == 200 and as_json(body).get("status") == "ok")
    status, _, body = server.request("GET", "/api/v1/limits")
    check("GET /api/v1/limits", status == 200 and "max_upload_bytes" in as_json(body))
    status, _, _ = server.request("GET", "/docs")
    check("Swagger page /docs loads", status == 200)

    opaque, transparent = png(), png(alpha=255)
    for path, params in IMAGE_ENDPOINTS:
        label = path.replace("/api/v1/", "") + (" " + json.dumps(params) if params else "")
        status, headers, body = server.post(path, opaque, params, origin=server.origin)
        picture = None
        try:
            picture = Image.open(io.BytesIO(body))
            picture.load()
        except Exception:
            pass
        check(
            f"{label}: valid PNG + headers",
            status == 200
            and picture is not None
            and picture.format == "PNG"
            and headers.get("x-image-width") == str(picture.width)
            and headers.get("x-image-height") == str(picture.height)
            and headers.get("access-control-allow-origin") == server.origin,
            f"status {status}",
        )
        status, headers, body = server.post(path, transparent, params)
        try:
            has_alpha = Image.open(io.BytesIO(body)).mode in ("RGBA", "LA", "PA")
        except Exception:
            has_alpha = False
        check(f"{label}: transparency kept", status == 200 and has_alpha and headers.get("x-image-has-alpha") == "true", f"status {status}")

    status, headers, body = server.post("/api/v1/transform/resize", opaque, {"width": 30, "height": 20})
    check("resize gives exactly 30x20", Image.open(io.BytesIO(body)).size == (30, 20))
    status, headers, body = server.post("/api/v1/export", transparent, {"format": "jpeg", "quality": 80})
    check("export as JPEG", status == 200 and headers.get("content-type") == "image/jpeg" and body[:2] == b"\xff\xd8")
    red = png(color=(255, 0, 0))
    status, _, body = server.post("/api/v1/export", red)
    check("colours are not swapped (red stays red)", Image.open(io.BytesIO(body)).convert("RGB").getpixel((0, 0)) == (255, 0, 0))

    status, _, body = server.post("/api/v1/analysis/info", transparent)
    info = as_json(body)
    check("analysis/info", status == 200 and info.get("width") == 64 and info.get("has_alpha") is True and info.get("format") == "PNG")
    status, _, body = server.post("/api/v1/analysis/histogram", opaque)
    histogram = as_json(body)
    check("analysis/histogram", status == 200 and len(histogram.get("channels", {}).get("red", [])) == 256)

    def error_check(name, response, expected_status, expected_code):
        status, headers, body = response
        data = as_json(body)
        check(name, status == expected_status and data.get("code") == expected_code and bool(data.get("detail")), f"got {status} {body[:80]!r}")

    error_check("not an image -> 400 invalid_image", server.post("/api/v1/adjust/grayscale", b"hello"), 400, "invalid_image")
    error_check("GIF -> 415 unsupported_format", server.post("/api/v1/adjust/grayscale", gif(), content_type="image/gif"), 415, "unsupported_format")
    error_check("width=0 -> 422", server.post("/api/v1/transform/resize", opaque, {"width": 0, "height": 5}), 422, "invalid_parameter")
    error_check("even blur kernel -> 422", server.post("/api/v1/filters/gaussian-blur", opaque, {"kernel_size": 4}), 422, "invalid_parameter")
    error_check("crop outside image -> 422", server.post("/api/v1/transform/crop", opaque, {"x": 60, "y": 0, "width": 10, "height": 10}), 422, "invalid_parameter")
    error_check("unknown URL -> 404 JSON", server.request("GET", "/nowhere"), 404, "not_found")
    status, headers, _ = server.post("/api/v1/adjust/grayscale", b"junk", origin=server.origin)
    check("error responses still carry CORS headers", status == 400 and headers.get("access-control-allow-origin") == server.origin)

    status, headers, _ = server.request(
        "OPTIONS",
        "/api/v1/transform/resize",
        headers={"Origin": server.origin, "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"},
    )
    check("CORS preflight allowed for the frontend origin", status == 200 and headers.get("access-control-allow-origin") == server.origin)
    status, headers, _ = server.request(
        "OPTIONS",
        "/api/v1/transform/resize",
        headers={"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"},
    )
    check("CORS preflight refused for another website", "access-control-allow-origin" not in headers)

    for path, expected in [("/resize", (200, 340, 200)), ("/rotate", (200, 48, 64)), ("/grayscale", (200, 64, 48)), ("/threshold", (200, 64, 48)), ("/rgb", (200, 64, 48))]:
        status, _, body = server.post(path, opaque)
        size = Image.open(io.BytesIO(body)).size if status == 200 else None
        check(f"legacy {path}", (status,) + (size or (0, 0)) == expected, f"got {status} {size}")
    status, _, body = server.post("/resize", b"nope")
    check("legacy error still has 'detail'", status == 400 and "detail" in as_json(body))

    if not args.skip_large:
        status, _, body = server.request("GET", "/api/v1/limits")
        limit = as_json(body).get("max_upload_bytes", 100 * 1024 * 1024)
        status, headers = oversized_upload(server, limit + 2 * 1024 * 1024)
        check(
            f"upload of {(limit + 2 * 1024 * 1024) // (1024 * 1024)} MB (over the limit) -> 413, readable by the browser",
            status == 413 and headers.get("access-control-allow-origin") == server.origin,
            f"got {status}",
        )

    print(f"\nSUMMARY: {results['PASS']} passed, {results['FAIL']} failed")
    print("RESULT: ALL GOOD" if not results["FAIL"] else "RESULT: PROBLEMS FOUND - send me this output")
    return 1 if results["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
